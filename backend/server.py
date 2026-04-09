from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Literal
from datetime import datetime, timedelta
from bson import ObjectId
import bcrypt
import jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 720  # 30 days

security = HTTPBearer()

# Create the main app
app = FastAPI(title="Turf Booking API")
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

# Pydantic Models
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
    ownerId: Optional[str] = None
    token: Optional[str] = None

class TurfCreate(BaseModel):
    name: str
    description: str
    location: str
    images: List[str] = []
    pricePerHour: float
    pricingReason: Optional[str] = ""
    amenities: List[str] = []

class TurfUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    images: Optional[List[str]] = None
    pricePerHour: Optional[float] = None
    pricingReason: Optional[str] = None
    amenities: Optional[List[str]] = None
    isActive: Optional[bool] = None

class TurfResponse(BaseModel):
    id: str
    ownerId: str
    ownerName: str
    ownerPhone: str
    name: str
    description: str
    location: str
    images: List[str]
    pricePerHour: float
    pricingReason: str
    amenities: List[str]
    isActive: bool
    createdAt: datetime

class BookingCreate(BaseModel):
    turfId: str
    customerId: Optional[str] = None
    customerName: str
    customerPhone: str
    date: str  # YYYY-MM-DD
    startTime: str  # HH:MM
    endTime: str  # HH:MM
    paymentMethod: Literal["online", "cash"] = "cash"
    discount: Optional[float] = 0
    discountReason: Optional[str] = ""

class BookingResponse(BaseModel):
    id: str
    turfId: str
    turfName: str
    customerId: Optional[str]
    customerName: str
    customerPhone: str
    date: str
    startTime: str
    endTime: str
    duration: float
    originalPrice: float
    finalPrice: float
    discount: float
    discountReason: str
    paymentStatus: str
    paymentMethod: str
    bookedBy: str
    bookedByRole: str
    status: str
    createdAt: datetime

class StaffCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    phone: str

# Auth Routes
@api_router.post("/auth/register", response_model=UserResponse)
async def register(user_data: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_dict = user_data.dict()
    user_dict['password'] = hash_password(user_data.password)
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
        ownerId=current_user.get('ownerId')
    )

# Turf Routes
@api_router.post("/turfs", response_model=TurfResponse)
async def create_turf(turf_data: TurfCreate, current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can create turfs")
    
    turf_dict = turf_data.dict()
    turf_dict['ownerId'] = ObjectId(current_user['_id'])
    turf_dict['isActive'] = True
    turf_dict['createdAt'] = datetime.utcnow()
    
    result = await db.turfs.insert_one(turf_dict)
    turf_dict['_id'] = result.inserted_id
    
    return TurfResponse(
        id=str(turf_dict['_id']),
        ownerId=current_user['_id'],
        ownerName=current_user['name'],
        ownerPhone=current_user['phone'],
        name=turf_dict['name'],
        description=turf_dict['description'],
        location=turf_dict['location'],
        images=turf_dict['images'],
        pricePerHour=turf_dict['pricePerHour'],
        pricingReason=turf_dict['pricingReason'],
        amenities=turf_dict['amenities'],
        isActive=turf_dict['isActive'],
        createdAt=turf_dict['createdAt']
    )

@api_router.get("/turfs", response_model=List[TurfResponse])
async def get_all_turfs():
    turfs = await db.turfs.find({"isActive": True}).to_list(1000)
    result = []
    
    for turf in turfs:
        owner = await db.users.find_one({"_id": turf['ownerId']})
        result.append(TurfResponse(
            id=str(turf['_id']),
            ownerId=str(turf['ownerId']),
            ownerName=owner['name'] if owner else "Unknown",
            ownerPhone=owner['phone'] if owner else "",
            name=turf['name'],
            description=turf['description'],
            location=turf['location'],
            images=turf['images'],
            pricePerHour=turf['pricePerHour'],
            pricingReason=turf.get('pricingReason', ''),
            amenities=turf['amenities'],
            isActive=turf['isActive'],
            createdAt=turf['createdAt']
        ))
    
    return result

@api_router.get("/turfs/my-turfs", response_model=List[TurfResponse])
async def get_my_turfs(current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can access this")
    
    turfs = await db.turfs.find({"ownerId": ObjectId(current_user['_id'])}).to_list(1000)
    result = []
    
    for turf in turfs:
        result.append(TurfResponse(
            id=str(turf['_id']),
            ownerId=current_user['_id'],
            ownerName=current_user['name'],
            ownerPhone=current_user['phone'],
            name=turf['name'],
            description=turf['description'],
            location=turf['location'],
            images=turf['images'],
            pricePerHour=turf['pricePerHour'],
            pricingReason=turf.get('pricingReason', ''),
            amenities=turf['amenities'],
            isActive=turf['isActive'],
            createdAt=turf['createdAt']
        ))
    
    return result

@api_router.get("/turfs/owner-turfs", response_model=List[TurfResponse])
async def get_owner_turfs(current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'staff':
        raise HTTPException(status_code=403, detail="Only staff can access this")
    
    if not current_user.get('ownerId'):
        raise HTTPException(status_code=400, detail="Staff not associated with any owner")
    
    owner = await db.users.find_one({"_id": ObjectId(current_user['ownerId'])})
    turfs = await db.turfs.find({"ownerId": ObjectId(current_user['ownerId']), "isActive": True}).to_list(1000)
    result = []
    
    for turf in turfs:
        result.append(TurfResponse(
            id=str(turf['_id']),
            ownerId=current_user['ownerId'],
            ownerName=owner['name'] if owner else "Unknown",
            ownerPhone=owner['phone'] if owner else "",
            name=turf['name'],
            description=turf['description'],
            location=turf['location'],
            images=turf['images'],
            pricePerHour=turf['pricePerHour'],
            pricingReason=turf.get('pricingReason', ''),
            amenities=turf['amenities'],
            isActive=turf['isActive'],
            createdAt=turf['createdAt']
        ))
    
    return result

@api_router.get("/turfs/{turf_id}", response_model=TurfResponse)
async def get_turf(turf_id: str):
    turf = await db.turfs.find_one({"_id": ObjectId(turf_id)})
    if not turf:
        raise HTTPException(status_code=404, detail="Turf not found")
    
    owner = await db.users.find_one({"_id": turf['ownerId']})
    
    return TurfResponse(
        id=str(turf['_id']),
        ownerId=str(turf['ownerId']),
        ownerName=owner['name'] if owner else "Unknown",
        ownerPhone=owner['phone'] if owner else "",
        name=turf['name'],
        description=turf['description'],
        location=turf['location'],
        images=turf['images'],
        pricePerHour=turf['pricePerHour'],
        pricingReason=turf.get('pricingReason', ''),
        amenities=turf['amenities'],
        isActive=turf['isActive'],
        createdAt=turf['createdAt']
    )

@api_router.put("/turfs/{turf_id}", response_model=TurfResponse)
async def update_turf(turf_id: str, turf_data: TurfUpdate, current_user: dict = Depends(get_current_user)):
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
    
    updated_turf = await db.turfs.find_one({"_id": ObjectId(turf_id)})
    
    return TurfResponse(
        id=str(updated_turf['_id']),
        ownerId=current_user['_id'],
        ownerName=current_user['name'],
        ownerPhone=current_user['phone'],
        name=updated_turf['name'],
        description=updated_turf['description'],
        location=updated_turf['location'],
        images=updated_turf['images'],
        pricePerHour=updated_turf['pricePerHour'],
        pricingReason=updated_turf.get('pricingReason', ''),
        amenities=updated_turf['amenities'],
        isActive=updated_turf['isActive'],
        createdAt=updated_turf['createdAt']
    )

@api_router.delete("/turfs/{turf_id}")
async def delete_turf(turf_id: str, current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can delete turfs")
    
    turf = await db.turfs.find_one({"_id": ObjectId(turf_id)})
    if not turf:
        raise HTTPException(status_code=404, detail="Turf not found")
    
    if str(turf['ownerId']) != current_user['_id']:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.turfs.update_one({"_id": ObjectId(turf_id)}, {"$set": {"isActive": False}})
    return {"message": "Turf deleted successfully"}

# Staff Routes
@api_router.post("/staff", response_model=UserResponse)
async def create_staff(staff_data: StaffCreate, current_user: dict = Depends(get_current_user)):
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
    user_dict['createdAt'] = datetime.utcnow()
    
    result = await db.users.insert_one(user_dict)
    
    return UserResponse(
        id=str(result.inserted_id),
        email=staff_data.email,
        name=staff_data.name,
        phone=staff_data.phone,
        role='staff',
        ownerId=current_user['_id']
    )

@api_router.get("/staff/my-staff", response_model=List[UserResponse])
async def get_my_staff(current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can access this")
    
    staff_list = await db.users.find({"ownerId": ObjectId(current_user['_id']), "role": "staff"}).to_list(1000)
    
    return [UserResponse(
        id=str(staff['_id']),
        email=staff['email'],
        name=staff['name'],
        phone=staff['phone'],
        role=staff['role'],
        ownerId=current_user['_id']
    ) for staff in staff_list]

# Booking Routes
@api_router.post("/bookings", response_model=BookingResponse)
async def create_booking(booking_data: BookingCreate, current_user: dict = Depends(get_current_user)):
    # Get turf
    turf = await db.turfs.find_one({"_id": ObjectId(booking_data.turfId)})
    if not turf:
        raise HTTPException(status_code=404, detail="Turf not found")
    
    # Calculate duration and price
    start_hour, start_min = map(int, booking_data.startTime.split(':'))
    end_hour, end_min = map(int, booking_data.endTime.split(':'))
    duration = (end_hour * 60 + end_min - start_hour * 60 - start_min) / 60
    
    if duration <= 0:
        raise HTTPException(status_code=400, detail="Invalid time range")
    
    original_price = duration * turf['pricePerHour']
    discount = booking_data.discount or 0
    final_price = original_price - discount
    
    # Check for overlapping bookings
    existing_booking = await db.bookings.find_one({
        "turfId": ObjectId(booking_data.turfId),
        "date": booking_data.date,
        "status": "confirmed",
        "$or": [
            {"startTime": {"$lt": booking_data.endTime}, "endTime": {"$gt": booking_data.startTime}}
        ]
    })
    
    if existing_booking:
        raise HTTPException(status_code=400, detail="Time slot already booked")
    
    booking_dict = {
        "turfId": ObjectId(booking_data.turfId),
        "customerId": ObjectId(booking_data.customerId) if booking_data.customerId else None,
        "customerName": booking_data.customerName,
        "customerPhone": booking_data.customerPhone,
        "date": booking_data.date,
        "startTime": booking_data.startTime,
        "endTime": booking_data.endTime,
        "duration": duration,
        "originalPrice": original_price,
        "finalPrice": final_price,
        "discount": discount,
        "discountReason": booking_data.discountReason or "",
        "paymentStatus": "paid" if booking_data.paymentMethod == "online" else "pending",
        "paymentMethod": booking_data.paymentMethod,
        "bookedBy": ObjectId(current_user['_id']),
        "bookedByRole": current_user['role'],
        "status": "confirmed",
        "createdAt": datetime.utcnow()
    }
    
    result = await db.bookings.insert_one(booking_dict)
    
    return BookingResponse(
        id=str(result.inserted_id),
        turfId=booking_data.turfId,
        turfName=turf['name'],
        customerId=booking_data.customerId,
        customerName=booking_data.customerName,
        customerPhone=booking_data.customerPhone,
        date=booking_data.date,
        startTime=booking_data.startTime,
        endTime=booking_data.endTime,
        duration=duration,
        originalPrice=original_price,
        finalPrice=final_price,
        discount=discount,
        discountReason=booking_dict['discountReason'],
        paymentStatus=booking_dict['paymentStatus'],
        paymentMethod=booking_data.paymentMethod,
        bookedBy=current_user['_id'],
        bookedByRole=current_user['role'],
        status="confirmed",
        createdAt=booking_dict['createdAt']
    )

@api_router.get("/bookings/my-bookings", response_model=List[BookingResponse])
async def get_my_bookings(current_user: dict = Depends(get_current_user)):
    if current_user['role'] == 'owner':
        # Get all turfs of owner
        turfs = await db.turfs.find({"ownerId": ObjectId(current_user['_id'])}).to_list(1000)
        turf_ids = [turf['_id'] for turf in turfs]
        bookings = await db.bookings.find({"turfId": {"$in": turf_ids}}).sort("createdAt", -1).to_list(1000)
    elif current_user['role'] == 'staff':
        # Get all turfs of staff's owner
        owner_turfs = await db.turfs.find({"ownerId": ObjectId(current_user['ownerId'])}).to_list(1000)
        turf_ids = [turf['_id'] for turf in owner_turfs]
        bookings = await db.bookings.find({"turfId": {"$in": turf_ids}}).sort("createdAt", -1).to_list(1000)
    else:
        # Customer bookings
        bookings = await db.bookings.find({"customerId": ObjectId(current_user['_id'])}).sort("createdAt", -1).to_list(1000)
    
    result = []
    for booking in bookings:
        turf = await db.turfs.find_one({"_id": booking['turfId']})
        result.append(BookingResponse(
            id=str(booking['_id']),
            turfId=str(booking['turfId']),
            turfName=turf['name'] if turf else "Unknown",
            customerId=str(booking['customerId']) if booking.get('customerId') else None,
            customerName=booking['customerName'],
            customerPhone=booking['customerPhone'],
            date=booking['date'],
            startTime=booking['startTime'],
            endTime=booking['endTime'],
            duration=booking['duration'],
            originalPrice=booking['originalPrice'],
            finalPrice=booking['finalPrice'],
            discount=booking['discount'],
            discountReason=booking.get('discountReason', ''),
            paymentStatus=booking['paymentStatus'],
            paymentMethod=booking['paymentMethod'],
            bookedBy=str(booking['bookedBy']),
            bookedByRole=booking['bookedByRole'],
            status=booking['status'],
            createdAt=booking['createdAt']
        ))
    
    return result

@api_router.get("/turfs/{turf_id}/availability")
async def get_availability(turf_id: str, date: str):
    bookings = await db.bookings.find({
        "turfId": ObjectId(turf_id),
        "date": date,
        "status": "confirmed"
    }).to_list(1000)
    
    booked_slots = [{
        "startTime": booking['startTime'],
        "endTime": booking['endTime']
    } for booking in bookings]
    
    return {"date": date, "bookedSlots": booked_slots}

# Reports
@api_router.get("/reports/daily")
async def get_daily_report(date: str, turfId: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can access reports")
    
    query = {"date": date, "status": "confirmed"}
    
    if turfId:
        turf = await db.turfs.find_one({"_id": ObjectId(turfId)})
        if not turf or str(turf['ownerId']) != current_user['_id']:
            raise HTTPException(status_code=403, detail="Not authorized")
        query["turfId"] = ObjectId(turfId)
    else:
        # Get all owner's turfs
        turfs = await db.turfs.find({"ownerId": ObjectId(current_user['_id'])}).to_list(1000)
        turf_ids = [turf['_id'] for turf in turfs]
        query["turfId"] = {"$in": turf_ids}
    
    bookings = await db.bookings.find(query).to_list(1000)
    
    total_bookings = len(bookings)
    total_revenue = sum(booking['finalPrice'] for booking in bookings)
    total_discount = sum(booking['discount'] for booking in bookings)
    
    # Convert ObjectIds to strings for JSON serialization
    serialized_bookings = []
    for booking in bookings:
        booking_dict = dict(booking)
        booking_dict['_id'] = str(booking_dict['_id'])
        booking_dict['turfId'] = str(booking_dict['turfId'])
        booking_dict['bookedBy'] = str(booking_dict['bookedBy'])
        if booking_dict.get('customerId'):
            booking_dict['customerId'] = str(booking_dict['customerId'])
        serialized_bookings.append(booking_dict)
    
    return {
        "date": date,
        "totalBookings": total_bookings,
        "totalRevenue": total_revenue,
        "totalDiscount": total_discount,
        "bookings": serialized_bookings
    }

@api_router.get("/reports/monthly")
async def get_monthly_report(month: int, year: int, turfId: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'owner':
        raise HTTPException(status_code=403, detail="Only owners can access reports")
    
    # Create date range for the month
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
    total_revenue = sum(booking['finalPrice'] for booking in bookings)
    total_discount = sum(booking['discount'] for booking in bookings)
    
    # Group by date
    daily_stats = {}
    for booking in bookings:
        date = booking['date']
        if date not in daily_stats:
            daily_stats[date] = {"bookings": 0, "revenue": 0, "discount": 0}
        daily_stats[date]['bookings'] += 1
        daily_stats[date]['revenue'] += booking['finalPrice']
        daily_stats[date]['discount'] += booking['discount']
    
    return {
        "month": month,
        "year": year,
        "totalBookings": total_bookings,
        "totalRevenue": total_revenue,
        "totalDiscount": total_discount,
        "dailyStats": daily_stats
    }

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
