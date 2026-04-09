from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Literal, Dict
from datetime import datetime, timedelta
from bson import ObjectId
import bcrypt
import jwt
import razorpay
import asyncio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 720

# Razorpay Configuration
RAZORPAY_KEY_ID = os.environ.get('RAZORPAY_KEY_ID')
RAZORPAY_KEY_SECRET = os.environ.get('RAZORPAY_KEY_SECRET')
razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

security = HTTPBearer()

app = FastAPI(title="Turf Booking API - Enhanced")
api_router = APIRouter(prefix="/api")

# Helper functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str, role: str) -> str:
    payload = {
        'user_id': user_id,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = decode_token(token)
    user = await db.users.find_one({"_id": ObjectId(payload['user_id'])})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    user['_id'] = str(user['_id'])
    if 'ownerId' in user and user['ownerId']:
        user['ownerId'] = str(user['ownerId'])
    return user

# Background task to release expired locks
async def release_expired_locks():
    while True:
        try:
            current_time = datetime.utcnow()
            await db.slot_locks.delete_many({
                "expiresAt": {"$lt": current_time},
                "lockedBy": {"$ne": "owner"},
                "lockedBy": {"$ne": "staff"}
            })
        except Exception as e:
            logging.error(f"Error releasing locks: {e}")
        await asyncio.sleep(30)  # Check every 30 seconds

# Pydantic Models
class LocationData(BaseModel):
    address: str
    city: str
    state: str
    pincode: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str
    phone: str
    role: Literal["owner", "staff", "customer"]
    ownerId: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    phone: str
    role: str
    walletBalance: float = 0.0
    ownerId: Optional[str] = None
    token: Optional[str] = None

class TurfCreate(BaseModel):
    name: str
    description: str
    location: LocationData
    images: List[str] = []
    pricePerHour: float
    advancePayment: Optional[float] = None
    pricingReason: Optional[str] = ""
    amenities: List[str] = []
    operatingHours: Dict[str, str] = {}  # {"start": "06:00", "end": "23:00"}

class TurfUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    location: Optional[LocationData] = None
    images: Optional[List[str]] = None
    pricePerHour: Optional[float] = None
    advancePayment: Optional[float] = None
    pricingReason: Optional[str] = None
    amenities: Optional[List[str]] = None
    operatingHours: Optional[Dict[str, str]] = None
    isActive: Optional[bool] = None

class TimeSlot(BaseModel):
    date: str  # YYYY-MM-DD
    startTime: str  # HH:MM (24-hour format)
    endTime: str  # HH:MM

class SlotLockRequest(BaseModel):
    turfId: str
    slots: List[TimeSlot]

class BookingCreate(BaseModel):
    turfId: str
    slots: List[TimeSlot]
    customerId: Optional[str] = None
    customerName: str
    customerPhone: str
    paymentType: Literal["full", "advance", "wallet"]
    paymentMethod: Literal["online", "cash", "wallet"]
    useWallet: bool = False
    couponCode: Optional[str] = None

class PaymentVerify(BaseModel):
    razorpay_payment_id: str
    razorpay_order_id: str
    razorpay_signature: str
    bookingId: str

class CouponCreate(BaseModel):
    code: str
    discountType: Literal["percentage", "fixed"]
    discountValue: float
    minBookingAmount: Optional[float] = 0
    maxDiscount: Optional[float] = None
    validFrom: datetime
    validTill: datetime
    usageLimit: Optional[int] = None

class ReviewCreate(BaseModel):
    turfId: str
    rating: float  # 1-5
    comment: str

class WalletTransaction(BaseModel):
    amount: float
    type: Literal["credit", "debit"]
    description: str

# Auth Routes (Same as before)
@api_router.post("/auth/register", response_model=UserResponse)
async def register(user_data: UserRegister):
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_dict = user_data.dict()
    user_dict['password'] = hash_password(user_data.password)
    user_dict['walletBalance'] = 0.0
    user_dict['createdAt'] = datetime.utcnow()
    
    if user_data.ownerId:
        user_dict['ownerId'] = ObjectId(user_data.ownerId)
    
    result = await db.users.insert_one(user_dict)
    user_id = str(result.inserted_id)
    
    token = create_token(user_id, user_data.role)
    
    return UserResponse(
        id=user_id,
        email=user_data.email,
        name=user_data.name,
        phone=user_data.phone,
        role=user_data.role,
        walletBalance=0.0,
        ownerId=user_data.ownerId,
        token=token
    )

@api_router.post("/auth/login", response_model=UserResponse)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user['password']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    user_id = str(user['_id'])
    token = create_token(user_id, user['role'])
    
    return UserResponse(
        id=user_id,
        email=user['email'],
        name=user['name'],
        phone=user['phone'],
        role=user['role'],
        walletBalance=user.get('walletBalance', 0.0),
        ownerId=str(user['ownerId']) if 'ownerId' in user and user['ownerId'] else None,
        token=token
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=current_user['_id'],
        email=current_user['email'],
        name=current_user['name'],
        phone=current_user['phone'],
        role=current_user['role'],
        walletBalance=current_user.get('walletBalance', 0.0),
        ownerId=current_user.get('ownerId')
    )

# Turf Routes with Enhanced Location
@api_router.post("/turfs")
async def create_turf(turf_data: TurfCreate, current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can create turfs")
    
    turf_dict = turf_data.dict()
    turf_dict['ownerId'] = ObjectId(current_user['_id'])
    turf_dict['isActive'] = True
    turf_dict['averageRating'] = 0.0
    turf_dict['totalReviews'] = 0
    turf_dict['createdAt'] = datetime.utcnow()
    
    result = await db.turfs.insert_one(turf_dict)
    
    return {"id": str(result.inserted_id), "message": "Turf created successfully"}

@api_router.get("/turfs")
async def get_all_turfs(
    city: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    radius: Optional[float] = 10.0  # km
):
    query = {"isActive": True}
    
    if city:
        query["location.city"] = {"$regex": city, "$options": "i"}
    
    turfs = await db.turfs.find(query).to_list(1000)
    
    # If location provided, calculate distance
    if latitude and longitude:
        for turf in turfs:
            if turf.get('location', {}).get('latitude') and turf.get('location', {}).get('longitude'):
                # Simple distance calculation (Haversine formula would be better)
                turf['distance'] = abs(turf['location']['latitude'] - latitude) + abs(turf['location']['longitude'] - longitude)
        
        turfs = [t for t in turfs if t.get('distance', 999) <= radius]
        turfs.sort(key=lambda x: x.get('distance', 999))
    
    # Get owner details
    result = []
    for turf in turfs:
        owner = await db.users.find_one({"_id": turf['ownerId']})
        turf['_id'] = str(turf['_id'])
        turf['ownerId'] = str(turf['ownerId'])
        turf['ownerName'] = owner['name'] if owner else "Unknown"
        turf['ownerPhone'] = owner['phone'] if owner else ""
        result.append(turf)
    
    return result

# Slot Lock System
@api_router.post("/slots/lock")
async def lock_slots(lock_data: SlotLockRequest, current_user: dict = Depends(get_current_user)):
    """Lock slots for 5 minutes for regular users"""
    locked_slots = []
    
    for slot in lock_data.slots:
        # Check if slot is already locked
        existing_lock = await db.slot_locks.find_one({
            "turfId": ObjectId(lock_data.turfId),
            "date": slot.date,
            "startTime": slot.startTime,
            "endTime": slot.endTime,
            "expiresAt": {"$gt": datetime.utcnow()}
        })
        
        if existing_lock:
            # If current user is owner/staff, allow override
            if current_user['role'] in ['owner', 'staff']:
                await db.slot_locks.delete_one({"_id": existing_lock['_id']})
            else:
                raise HTTPException(status_code=409, detail=f"Slot {slot.startTime}-{slot.endTime} is already locked")
        
        # Create new lock
        lock_duration = 5 if current_user['role'] == 'customer' else 30  # 5 min for customers, 30 min for staff/owners
        
        lock_doc = {
            "turfId": ObjectId(lock_data.turfId),
            "date": slot.date,
            "startTime": slot.startTime,
            "endTime": slot.endTime,
            "lockedBy": current_user['_id'],
            "lockedByRole": current_user['role'],
            "createdAt": datetime.utcnow(),
            "expiresAt": datetime.utcnow() + timedelta(minutes=lock_duration)
        }
        
        result = await db.slot_locks.insert_one(lock_doc)
        locked_slots.append({
            "lockId": str(result.inserted_id),
            "slot": slot.dict(),
            "expiresAt": lock_doc['expiresAt'].isoformat()
        })
    
    return {"lockedSlots": locked_slots, "message": f"Slots locked for {lock_duration} minutes"}

@api_router.get("/slots/available/{turf_id}")
async def get_available_slots(turf_id: str, date: str):
    """Get available time slots for a specific date"""
    turf = await db.turfs.find_one({"_id": ObjectId(turf_id)})
    if not turf:
        raise HTTPException(status_code=404, detail="Turf not found")
    
    # Get operating hours
    operating_hours = turf.get('operatingHours', {"start": "06:00", "end": "23:00"})
    start_hour = int(operating_hours['start'].split(':')[0])
    end_hour = int(operating_hours['end'].split(':')[0])
    
    # Generate all possible slots
    all_slots = []
    for hour in range(start_hour, end_hour):
        all_slots.append({
            "startTime": f"{hour:02d}:00",
            "endTime": f"{(hour+1):02d}:00"
        })
    
    # Get booked slots
    bookings = await db.bookings.find({
        "turfId": ObjectId(turf_id),
        "date": date,
        "status": {"$in": ["confirmed", "pending"]}
    }).to_list(1000)
    
    booked_slots = set()
    for booking in bookings:
        for slot in booking.get('slots', []):
            booked_slots.add(f"{slot['startTime']}-{slot['endTime']}")
    
    # Get locked slots
    locked_slots_docs = await db.slot_locks.find({
        "turfId": ObjectId(turf_id),
        "date": date,
        "expiresAt": {"$gt": datetime.utcnow()}
    }).to_list(1000)
    
    locked_slots = {}
    for lock in locked_slots_docs:
        key = f"{lock['startTime']}-{lock['endTime']}"
        locked_slots[key] = {
            "lockedBy": lock['lockedByRole'],
            "expiresAt": lock['expiresAt'].isoformat()
        }
    
    # Mark slots as available/booked/locked
    result_slots = []
    for slot in all_slots:
        key = f"{slot['startTime']}-{slot['endTime']}"
        slot_info = {
            **slot,
            "status": "available"
        }
        
        if key in booked_slots:
            slot_info['status'] = "booked"
        elif key in locked_slots:
            slot_info['status'] = "locked"
            slot_info['lockInfo'] = locked_slots[key]
        
        result_slots.append(slot_info)
    
    return {"date": date, "slots": result_slots}

# Booking with Payment Integration
@api_router.post("/bookings/create")
async def create_booking(booking_data: BookingCreate, current_user: dict = Depends(get_current_user)):
    """Create booking with payment options"""
    turf = await db.turfs.find_one({"_id": ObjectId(booking_data.turfId)})
    if not turf:
        raise HTTPException(status_code=404, detail="Turf not found")
    
    # Calculate total price
    total_hours = len(booking_data.slots)
    original_price = total_hours * turf['pricePerHour']
    
    # Apply coupon if provided
    discount = 0.0
    if booking_data.couponCode:
        coupon = await db.coupons.find_one({
            "code": booking_data.couponCode,
            "isActive": True,
            "validFrom": {"$lte": datetime.utcnow()},
            "validTill": {"$gte": datetime.utcnow()}
        })
        
        if coupon:
            if coupon.get('minBookingAmount', 0) <= original_price:
                if coupon['discountType'] == 'percentage':
                    discount = (original_price * coupon['discountValue']) / 100
                    if coupon.get('maxDiscount'):
                        discount = min(discount, coupon['maxDiscount'])
                else:
                    discount = coupon['discountValue']
    
    final_price = original_price - discount
    
    # Determine payment amount based on payment type
    if booking_data.paymentType == "advance":
        payment_amount = turf.get('advancePayment', final_price * 0.3)  # 30% default
    else:
        payment_amount = final_price
    
    # Wallet payment
    if booking_data.useWallet and booking_data.paymentMethod == "wallet":
        user = await db.users.find_one({"_id": ObjectId(current_user['_id'])})
        wallet_balance = user.get('walletBalance', 0.0)
        
        if wallet_balance < payment_amount:
            raise HTTPException(status_code=400, detail="Insufficient wallet balance")
        
        # Deduct from wallet
        await db.users.update_one(
            {"_id": ObjectId(current_user['_id'])},
            {"$inc": {"walletBalance": -payment_amount}}
        )
        
        # Create wallet transaction
        await db.wallet_transactions.insert_one({
            "userId": ObjectId(current_user['_id']),
            "amount": payment_amount,
            "type": "debit",
            "description": f"Booking payment for {turf['name']}",
            "createdAt": datetime.utcnow()
        })
        
        payment_status = "paid"
        payment_id = f"wallet_{datetime.utcnow().timestamp()}"
    
    elif booking_data.paymentMethod == "online":
        # Create Razorpay order
        razorpay_order = razorpay_client.order.create({
            "amount": int(payment_amount * 100),  # Amount in paise
            "currency": "INR",
            "payment_capture": 1
        })
        payment_status = "pending"
        payment_id = razorpay_order['id']
    else:
        payment_status = "pending"
        payment_id = None
    
    # Create booking
    booking_dict = {
        "turfId": ObjectId(booking_data.turfId),
        "turfName": turf['name'],
        "customerId": ObjectId(booking_data.customerId) if booking_data.customerId else ObjectId(current_user['_id']),
        "customerName": booking_data.customerName,
        "customerPhone": booking_data.customerPhone,
        "slots": [slot.dict() for slot in booking_data.slots],
        "originalPrice": original_price,
        "discount": discount,
        "finalPrice": final_price,
        "paymentType": booking_data.paymentType,
        "amountPaid": payment_amount,
        "amountDue": final_price - payment_amount,
        "paymentStatus": payment_status,
        "paymentMethod": booking_data.paymentMethod,
        "paymentId": payment_id,
        "couponCode": booking_data.couponCode,
        "bookedBy": ObjectId(current_user['_id']),
        "bookedByRole": current_user['role'],
        "status": "confirmed" if payment_status == "paid" else "pending",
        "createdAt": datetime.utcnow()
    }
    
    result = await db.bookings.insert_one(booking_dict)
    
    # Release slot locks
    for slot in booking_data.slots:
        await db.slot_locks.delete_many({
            "turfId": ObjectId(booking_data.turfId),
            "date": slot.date,
            "startTime": slot.startTime,
            "lockedBy": current_user['_id']
        })
    
    return {
        "bookingId": str(result.inserted_id),
        "razorpayOrderId": payment_id if booking_data.paymentMethod == "online" else None,
        "amount": payment_amount,
        "message": "Booking created successfully"
    }

@api_router.post("/payments/verify")
async def verify_payment(payment_data: PaymentVerify):
    """Verify Razorpay payment"""
    try:
        # Verify signature
        razorpay_client.utility.verify_payment_signature({
            'razorpay_order_id': payment_data.razorpay_order_id,
            'razorpay_payment_id': payment_data.razorpay_payment_id,
            'razorpay_signature': payment_data.razorpay_signature
        })
        
        # Update booking
        await db.bookings.update_one(
            {"_id": ObjectId(payment_data.bookingId)},
            {
                "$set": {
                    "paymentStatus": "paid",
                    "paymentId": payment_data.razorpay_payment_id,
                    "status": "confirmed",
                    "paidAt": datetime.utcnow()
                }
            }
        )
        
        return {"success": True, "message": "Payment verified successfully"}
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Payment verification failed: {str(e)}")

# Reviews & Ratings
@api_router.post("/reviews")
async def create_review(review_data: ReviewCreate, current_user: dict = Depends(get_current_user)):
    """Create review for a turf"""
    # Check if user has booked this turf
    booking = await db.bookings.find_one({
        "turfId": ObjectId(review_data.turfId),
        "customerId": ObjectId(current_user['_id']),
        "status": "completed"
    })
    
    if not booking:
        raise HTTPException(status_code=403, detail="You can only review turfs you have booked")
    
    review_dict = {
        "turfId": ObjectId(review_data.turfId),
        "userId": ObjectId(current_user['_id']),
        "userName": current_user['name'],
        "rating": review_data.rating,
        "comment": review_data.comment,
        "createdAt": datetime.utcnow()
    }
    
    result = await db.reviews.insert_one(review_dict)
    
    # Update turf average rating
    reviews = await db.reviews.find({"turfId": ObjectId(review_data.turfId)}).to_list(1000)
    avg_rating = sum(r['rating'] for r in reviews) / len(reviews)
    
    await db.turfs.update_one(
        {"_id": ObjectId(review_data.turfId)},
        {
            "$set": {
                "averageRating": round(avg_rating, 1),
                "totalReviews": len(reviews)
            }
        }
    )
    
    return {"id": str(result.inserted_id), "message": "Review added successfully"}

@api_router.get("/reviews/{turf_id}")
async def get_reviews(turf_id: str):
    """Get all reviews for a turf"""
    reviews = await db.reviews.find({"turfId": ObjectId(turf_id)}).sort("createdAt", -1).to_list(1000)
    
    for review in reviews:
        review['_id'] = str(review['_id'])
        review['turfId'] = str(review['turfId'])
        review['userId'] = str(review['userId'])
    
    return reviews

# Wallet Management
@api_router.post("/wallet/add")
async def add_to_wallet(transaction: WalletTransaction, current_user: dict = Depends(get_current_user)):
    """Add money to wallet"""
    if transaction.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    
    # Create Razorpay order for wallet recharge
    razorpay_order = razorpay_client.order.create({
        "amount": int(transaction.amount * 100),
        "currency": "INR",
        "payment_capture": 1
    })
    
    return {
        "orderId": razorpay_order['id'],
        "amount": transaction.amount,
        "message": "Complete payment to add money to wallet"
    }

@api_router.post("/wallet/credit")
async def credit_wallet(payment_data: PaymentVerify, current_user: dict = Depends(get_current_user)):
    """Credit wallet after successful payment"""
    try:
        # Verify payment
        razorpay_client.utility.verify_payment_signature({
            'razorpay_order_id': payment_data.razorpay_order_id,
            'razorpay_payment_id': payment_data.razorpay_payment_id,
            'razorpay_signature': payment_data.razorpay_signature
        })
        
        # Get payment details
        payment = razorpay_client.payment.fetch(payment_data.razorpay_payment_id)
        amount = payment['amount'] / 100
        
        # Credit wallet
        await db.users.update_one(
            {"_id": ObjectId(current_user['_id'])},
            {"$inc": {"walletBalance": amount}}
        )
        
        # Create transaction record
        await db.wallet_transactions.insert_one({
            "userId": ObjectId(current_user['_id']),
            "amount": amount,
            "type": "credit",
            "description": "Wallet recharge",
            "paymentId": payment_data.razorpay_payment_id,
            "createdAt": datetime.utcnow()
        })
        
        return {"success": True, "amount": amount, "message": "Wallet credited successfully"}
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Wallet credit failed: {str(e)}")

@api_router.get("/wallet/balance")
async def get_wallet_balance(current_user: dict = Depends(get_current_user)):
    """Get current wallet balance"""
    user = await db.users.find_one({"_id": ObjectId(current_user['_id'])})
    return {"balance": user.get('walletBalance', 0.0)}

@api_router.get("/wallet/transactions")
async def get_wallet_transactions(current_user: dict = Depends(get_current_user)):
    """Get wallet transaction history"""
    transactions = await db.wallet_transactions.find({
        "userId": ObjectId(current_user['_id'])
    }).sort("createdAt", -1).to_list(100)
    
    for txn in transactions:
        txn['_id'] = str(txn['_id'])
        txn['userId'] = str(txn['userId'])
    
    return transactions

# Coupon Management
@api_router.post("/coupons")
async def create_coupon(coupon_data: CouponCreate, current_user: dict = Depends(get_current_user)):
    """Create coupon (Owner only)"""
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can create coupons")
    
    coupon_dict = coupon_data.dict()
    coupon_dict['ownerId'] = ObjectId(current_user['_id'])
    coupon_dict['isActive'] = True
    coupon_dict['usedCount'] = 0
    coupon_dict['createdAt'] = datetime.utcnow()
    
    result = await db.coupons.insert_one(coupon_dict)
    return {"id": str(result.inserted_id), "message": "Coupon created successfully"}

@api_router.get("/coupons/validate/{code}")
async def validate_coupon(code: str):
    """Validate coupon code"""
    coupon = await db.coupons.find_one({
        "code": code,
        "isActive": True,
        "validFrom": {"$lte": datetime.utcnow()},
        "validTill": {"$gte": datetime.utcnow()}
    })
    
    if not coupon:
        raise HTTPException(status_code=404, detail="Invalid or expired coupon")
    
    if coupon.get('usageLimit') and coupon['usedCount'] >= coupon['usageLimit']:
        raise HTTPException(status_code=400, detail="Coupon usage limit reached")
    
    coupon['_id'] = str(coupon['_id'])
    coupon['ownerId'] = str(coupon['ownerId'])
    
    return coupon

# Cancellation & Refund
@api_router.post("/bookings/{booking_id}/cancel")
async def cancel_booking(booking_id: str, current_user: dict = Depends(get_current_user)):
    """Cancel booking and process refund"""
    booking = await db.bookings.find_one({"_id": ObjectId(booking_id)})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if str(booking['customerId']) != current_user['_id']:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if booking['status'] == 'cancelled':
        raise HTTPException(status_code=400, detail="Booking already cancelled")
    
    # Calculate refund based on cancellation policy
    # Example: Full refund if cancelled 24 hours before, 50% if within 24 hours
    booking_date = datetime.strptime(booking['slots'][0]['date'], '%Y-%m-%d')
    hours_until_booking = (booking_date - datetime.utcnow()).total_seconds() / 3600
    
    if hours_until_booking > 24:
        refund_percentage = 100
    elif hours_until_booking > 6:
        refund_percentage = 50
    else:
        refund_percentage = 0
    
    refund_amount = (booking['amountPaid'] * refund_percentage) / 100
    
    # Process refund to wallet
    if refund_amount > 0:
        await db.users.update_one(
            {"_id": booking['customerId']},
            {"$inc": {"walletBalance": refund_amount}}
        )
        
        await db.wallet_transactions.insert_one({
            "userId": booking['customerId'],
            "amount": refund_amount,
            "type": "credit",
            "description": f"Refund for cancelled booking ({refund_percentage}%)",
            "bookingId": ObjectId(booking_id),
            "createdAt": datetime.utcnow()
        })
    
    # Update booking status
    await db.bookings.update_one(
        {"_id": ObjectId(booking_id)},
        {
            "$set": {
                "status": "cancelled",
                "cancelledAt": datetime.utcnow(),
                "refundAmount": refund_amount,
                "refundPercentage": refund_percentage
            }
        }
    )
    
    return {
        "message": "Booking cancelled successfully",
        "refundAmount": refund_amount,
        "refundPercentage": refund_percentage
    }

# Staff Management
class StaffCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    phone: str

@api_router.post("/staff")
async def create_staff(staff_data: StaffCreate, current_user: dict = Depends(get_current_user)):
    """Create staff member (Owner only)"""
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can create staff")
    
    # Check if email exists
    existing_user = await db.users.find_one({"email": staff_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_dict = staff_data.dict()
    user_dict['password'] = hash_password(staff_data.password)
    user_dict['role'] = 'staff'
    user_dict['ownerId'] = ObjectId(current_user['_id'])
    user_dict['walletBalance'] = 0.0
    user_dict['createdAt'] = datetime.utcnow()
    
    result = await db.users.insert_one(user_dict)
    
    return {
        "id": str(result.inserted_id),
        "email": staff_data.email,
        "name": staff_data.name,
        "phone": staff_data.phone,
        "role": "staff",
        "ownerId": current_user['_id']
    }

@api_router.get("/staff/my-staff")
async def get_my_staff(current_user: dict = Depends(get_current_user)):
    """Get all staff members (Owner only)"""
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can access this")
    
    staff_list = await db.users.find({
        "ownerId": ObjectId(current_user['_id']),
        "role": "staff"
    }).to_list(1000)
    
    result = []
    for staff in staff_list:
        result.append({
            "id": str(staff['_id']),
            "email": staff['email'],
            "name": staff['name'],
            "phone": staff['phone'],
            "role": staff['role'],
            "ownerId": current_user['_id']
        })
    
    return result

# Turf Routes - Missing endpoints
@api_router.get("/turfs/my-turfs")
async def get_my_turfs(current_user: dict = Depends(get_current_user)):
    """Get owner's turfs"""
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can access this")
    
    turfs = await db.turfs.find({"ownerId": ObjectId(current_user['_id'])}).to_list(1000)
    result = []
    
    for turf in turfs:
        result.append({
            "id": str(turf['_id']),
            "ownerId": current_user['_id'],
            "ownerName": current_user['name'],
            "ownerPhone": current_user['phone'],
            "name": turf['name'],
            "description": turf['description'],
            "location": turf.get('location', {}),
            "images": turf['images'],
            "pricePerHour": turf['pricePerHour'],
            "advancePayment": turf.get('advancePayment'),
            "pricingReason": turf.get('pricingReason', ''),
            "amenities": turf['amenities'],
            "isActive": turf['isActive'],
            "averageRating": turf.get('averageRating', 0.0),
            "totalReviews": turf.get('totalReviews', 0),
            "createdAt": turf['createdAt']
        })
    
    return result

@api_router.get("/turfs/owner-turfs")
async def get_owner_turfs(current_user: dict = Depends(get_current_user)):
    """Get owner's turfs (for staff)"""
    if current_user['role'] != 'staff':
        raise HTTPException(status_code=403, detail="Only staff can access this")
    
    if not current_user.get('ownerId'):
        raise HTTPException(status_code=400, detail="Staff not associated with any owner")
    
    owner = await db.users.find_one({"_id": ObjectId(current_user['ownerId'])})
    turfs = await db.turfs.find({
        "ownerId": ObjectId(current_user['ownerId']),
        "isActive": True
    }).to_list(1000)
    
    result = []
    for turf in turfs:
        result.append({
            "id": str(turf['_id']),
            "ownerId": current_user['ownerId'],
            "ownerName": owner['name'] if owner else "Unknown",
            "ownerPhone": owner['phone'] if owner else "",
            "name": turf['name'],
            "description": turf['description'],
            "location": turf.get('location', {}),
            "images": turf['images'],
            "pricePerHour": turf['pricePerHour'],
            "advancePayment": turf.get('advancePayment'),
            "pricingReason": turf.get('pricingReason', ''),
            "amenities": turf['amenities'],
            "isActive": turf['isActive'],
            "averageRating": turf.get('averageRating', 0.0),
            "totalReviews": turf.get('totalReviews', 0),
            "createdAt": turf['createdAt']
        })
    
    return result

@api_router.get("/turfs/{turf_id}")
async def get_turf(turf_id: str):
    """Get single turf details"""
    turf = await db.turfs.find_one({"_id": ObjectId(turf_id)})
    if not turf:
        raise HTTPException(status_code=404, detail="Turf not found")
    
    owner = await db.users.find_one({"_id": turf['ownerId']})
    
    return {
        "id": str(turf['_id']),
        "ownerId": str(turf['ownerId']),
        "ownerName": owner['name'] if owner else "Unknown",
        "ownerPhone": owner['phone'] if owner else "",
        "name": turf['name'],
        "description": turf['description'],
        "location": turf.get('location', {}),
        "images": turf['images'],
        "pricePerHour": turf['pricePerHour'],
        "advancePayment": turf.get('advancePayment'),
        "pricingReason": turf.get('pricingReason', ''),
        "amenities": turf['amenities'],
        "isActive": turf['isActive'],
        "averageRating": turf.get('averageRating', 0.0),
        "totalReviews": turf.get('totalReviews', 0),
        "operatingHours": turf.get('operatingHours', {"start": "06:00", "end": "23:00"}),
        "createdAt": turf['createdAt']
    }

@api_router.put("/turfs/{turf_id}")
async def update_turf(turf_id: str, turf_data: TurfUpdate, current_user: dict = Depends(get_current_user)):
    """Update turf details"""
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can update turfs")
    
    turf = await db.turfs.find_one({"_id": ObjectId(turf_id)})
    if not turf:
        raise HTTPException(status_code=404, detail="Turf not found")
    
    if str(turf['ownerId']) != current_user['_id']:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_data = {k: v for k, v in turf_data.dict().items() if v is not None}
    if update_data:
        await db.turfs.update_one({"_id": ObjectId(turf_id)}, {"$set": update_data})
    
    return {"message": "Turf updated successfully"}

@api_router.delete("/turfs/{turf_id}")
async def delete_turf(turf_id: str, current_user: dict = Depends(get_current_user)):
    """Delete turf (soft delete)"""
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can delete turfs")
    
    turf = await db.turfs.find_one({"_id": ObjectId(turf_id)})
    if not turf:
        raise HTTPException(status_code=404, detail="Turf not found")
    
    if str(turf['ownerId']) != current_user['_id']:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.turfs.update_one(
        {"_id": ObjectId(turf_id)},
        {"$set": {"isActive": False}}
    )
    
    return {"message": "Turf deleted successfully"}

# Reports
@api_router.get("/reports/daily")
async def get_daily_report(date: str, turfId: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    """Get daily report"""
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can access reports")
    
    query = {"date": date, "status": "confirmed"}
    
    if turfId:
        turf = await db.turfs.find_one({"_id": ObjectId(turfId)})
        if not turf or str(turf['ownerId']) != current_user['_id']:
            raise HTTPException(status_code=403, detail="Not authorized")
        query["turfId"] = ObjectId(turfId)
    else:
        turfs = await db.turfs.find({"ownerId": ObjectId(current_user['_id'])}).to_list(1000)
        turf_ids = [turf['_id'] for turf in turfs]
        query["turfId"] = {"$in": turf_ids}
    
    bookings = await db.bookings.find(query).to_list(1000)
    
    total_bookings = len(bookings)
    total_revenue = sum(booking.get('finalPrice', 0) for booking in bookings)
    total_discount = sum(booking.get('discount', 0) for booking in bookings)
    
    return {
        "date": date,
        "totalBookings": total_bookings,
        "totalRevenue": total_revenue,
        "totalDiscount": total_discount
    }

@api_router.get("/reports/monthly")
async def get_monthly_report(month: int, year: int, turfId: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    """Get monthly report"""
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can access reports")
    
    start_date = f"{year}-{month:02d}-01"
    if month == 12:
        end_date = f"{year + 1}-01-01"
    else:
        end_date = f"{year}-{month + 1:02d}-01"
    
    query = {"date": {"$gte": start_date, "$lt": end_date}, "status": "confirmed"}
    
    if turfId:
        turf = await db.turfs.find_one({"_id": ObjectId(turfId)})
        if not turf or str(turf['ownerId']) != current_user['_id']:
            raise HTTPException(status_code=403, detail="Not authorized")
        query["turfId"] = ObjectId(turfId)
    else:
        turfs = await db.turfs.find({"ownerId": ObjectId(current_user['_id'])}).to_list(1000)
        turf_ids = [turf['_id'] for turf in turfs]
        query["turfId"] = {"$in": turf_ids}
    
    bookings = await db.bookings.find(query).to_list(1000)
    
    total_bookings = len(bookings)
    total_revenue = sum(booking.get('finalPrice', 0) for booking in bookings)
    total_discount = sum(booking.get('discount', 0) for booking in bookings)
    
    daily_stats = {}
    for booking in bookings:
        date = booking.get('date', '')
        if date not in daily_stats:
            daily_stats[date] = {"bookings": 0, "revenue": 0, "discount": 0}
        daily_stats[date]['bookings'] += 1
        daily_stats[date]['revenue'] += booking.get('finalPrice', 0)
        daily_stats[date]['discount'] += booking.get('discount', 0)
    
    return {
        "month": month,
        "year": year,
        "totalBookings": total_bookings,
        "totalRevenue": total_revenue,
        "totalDiscount": total_discount,
        "dailyStats": daily_stats
    }

@api_router.get("/bookings/my-bookings")
async def get_my_bookings(current_user: dict = Depends(get_current_user)):
    if current_user['role'] == 'owner':
        turfs = await db.turfs.find({"ownerId": ObjectId(current_user['_id'])}).to_list(1000)
        turf_ids = [turf['_id'] for turf in turfs]
        bookings = await db.bookings.find({"turfId": {"$in": turf_ids}}).sort("createdAt", -1).to_list(1000)
    elif current_user['role'] == 'staff':
        owner_turfs = await db.turfs.find({"ownerId": ObjectId(current_user['ownerId'])}).to_list(1000)
        turf_ids = [turf['_id'] for turf in owner_turfs]
        bookings = await db.bookings.find({"turfId": {"$in": turf_ids}}).sort("createdAt", -1).to_list(1000)
    else:
        bookings = await db.bookings.find({"customerId": ObjectId(current_user['_id'])}).sort("createdAt", -1).to_list(1000)
    
    for booking in bookings:
        booking['_id'] = str(booking['_id'])
        booking['turfId'] = str(booking['turfId'])
        booking['customerId'] = str(booking['customerId'])
        booking['bookedBy'] = str(booking['bookedBy'])
    
    return bookings

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

@app.on_event("startup")
async def startup():
    asyncio.create_task(release_expired_locks())

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
