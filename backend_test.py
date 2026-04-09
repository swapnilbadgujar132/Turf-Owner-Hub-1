#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Turf Booking Application
Tests all authentication, turf management, staff management, booking, and reporting endpoints
"""

import requests
import json
import sys
from datetime import datetime, timedelta

# Backend URL from frontend .env
BACKEND_URL = "https://turf-owner-hub-1.preview.emergentagent.com/api"

# Test credentials from test_credentials.md
OWNER_CREDENTIALS = {
    "email": "owner@test.com",
    "password": "owner123",
    "name": "Test Owner",
    "phone": "1234567890",
    "role": "owner"
}

CUSTOMER_CREDENTIALS = {
    "email": "customer@test.com", 
    "password": "customer123",
    "name": "Test Customer",
    "phone": "0987654321",
    "role": "customer"
}

STAFF_CREDENTIALS = {
    "email": "staff@test.com",
    "password": "staff123", 
    "name": "Test Staff",
    "phone": "1122334455"
}

# Global variables to store tokens and IDs
owner_token = None
customer_token = None
staff_token = None
turf_id = None
booking_id = None
staff_id = None

def print_test_result(test_name, success, details=""):
    """Print formatted test results"""
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status} {test_name}")
    if details:
        print(f"   Details: {details}")
    if not success:
        print(f"   Error: {details}")
    print()

def make_request(method, endpoint, data=None, headers=None, params=None):
    """Make HTTP request with error handling"""
    url = f"{BACKEND_URL}{endpoint}"
    try:
        if method.upper() == "GET":
            response = requests.get(url, headers=headers, params=params, timeout=30)
        elif method.upper() == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=30)
        elif method.upper() == "PUT":
            response = requests.put(url, json=data, headers=headers, timeout=30)
        elif method.upper() == "DELETE":
            response = requests.delete(url, headers=headers, timeout=30)
        else:
            return None, f"Unsupported method: {method}"
        
        return response, None
    except requests.exceptions.RequestException as e:
        return None, str(e)

def test_auth_register_owner():
    """Test owner registration"""
    global owner_token
    
    response, error = make_request("POST", "/auth/register", OWNER_CREDENTIALS)
    if error:
        print_test_result("Owner Registration", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 201 or response.status_code == 200:
        data = response.json()
        if 'token' in data:
            owner_token = data['token']
            print_test_result("Owner Registration", True, f"Owner registered with ID: {data.get('id')}")
            return True
        else:
            print_test_result("Owner Registration", False, "No token in response")
            return False
    elif response.status_code == 400 and "already registered" in response.text:
        # User already exists, try to login
        return test_auth_login_owner()
    else:
        print_test_result("Owner Registration", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_auth_register_customer():
    """Test customer registration"""
    global customer_token
    
    response, error = make_request("POST", "/auth/register", CUSTOMER_CREDENTIALS)
    if error:
        print_test_result("Customer Registration", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 201 or response.status_code == 200:
        data = response.json()
        if 'token' in data:
            customer_token = data['token']
            print_test_result("Customer Registration", True, f"Customer registered with ID: {data.get('id')}")
            return True
        else:
            print_test_result("Customer Registration", False, "No token in response")
            return False
    elif response.status_code == 400 and "already registered" in response.text:
        # User already exists, try to login
        return test_auth_login_customer()
    else:
        print_test_result("Customer Registration", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_auth_login_owner():
    """Test owner login"""
    global owner_token
    
    login_data = {
        "email": OWNER_CREDENTIALS["email"],
        "password": OWNER_CREDENTIALS["password"]
    }
    
    response, error = make_request("POST", "/auth/login", login_data)
    if error:
        print_test_result("Owner Login", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        if 'token' in data:
            owner_token = data['token']
            print_test_result("Owner Login", True, f"Owner logged in with role: {data.get('role')}")
            return True
        else:
            print_test_result("Owner Login", False, "No token in response")
            return False
    else:
        print_test_result("Owner Login", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_auth_login_customer():
    """Test customer login"""
    global customer_token
    
    login_data = {
        "email": CUSTOMER_CREDENTIALS["email"],
        "password": CUSTOMER_CREDENTIALS["password"]
    }
    
    response, error = make_request("POST", "/auth/login", login_data)
    if error:
        print_test_result("Customer Login", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        if 'token' in data:
            customer_token = data['token']
            print_test_result("Customer Login", True, f"Customer logged in with role: {data.get('role')}")
            return True
        else:
            print_test_result("Customer Login", False, "No token in response")
            return False
    else:
        print_test_result("Customer Login", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_auth_me():
    """Test get current user endpoint"""
    if not owner_token:
        print_test_result("Get Current User", False, "No owner token available")
        return False
    
    headers = {"Authorization": f"Bearer {owner_token}"}
    response, error = make_request("GET", "/auth/me", headers=headers)
    
    if error:
        print_test_result("Get Current User", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Get Current User", True, f"User: {data.get('name')} ({data.get('role')})")
        return True
    else:
        print_test_result("Get Current User", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_create_turf():
    """Test turf creation by owner"""
    global turf_id
    
    if not owner_token:
        print_test_result("Create Turf", False, "No owner token available")
        return False
    
    turf_data = {
        "name": "Premium Football Turf",
        "description": "High-quality artificial grass football turf with floodlights",
        "location": "Downtown Sports Complex, Main Street",
        "pricePerHour": 150.0,
        "pricingReason": "Premium location with professional facilities",
        "amenities": ["Floodlights", "Changing Rooms", "Parking", "Water Facility"]
    }
    
    headers = {"Authorization": f"Bearer {owner_token}"}
    response, error = make_request("POST", "/turfs", turf_data, headers)
    
    if error:
        print_test_result("Create Turf", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200 or response.status_code == 201:
        data = response.json()
        turf_id = data.get('id')
        print_test_result("Create Turf", True, f"Turf created with ID: {turf_id}")
        return True
    else:
        print_test_result("Create Turf", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_get_my_turfs():
    """Test get owner's turfs"""
    if not owner_token:
        print_test_result("Get My Turfs", False, "No owner token available")
        return False
    
    headers = {"Authorization": f"Bearer {owner_token}"}
    response, error = make_request("GET", "/turfs/my-turfs", headers=headers)
    
    if error:
        print_test_result("Get My Turfs", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Get My Turfs", True, f"Found {len(data)} turfs")
        return True
    else:
        print_test_result("Get My Turfs", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_get_all_turfs():
    """Test get all turfs (public endpoint)"""
    response, error = make_request("GET", "/turfs")
    
    if error:
        print_test_result("Get All Turfs", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Get All Turfs", True, f"Found {len(data)} public turfs")
        return True
    else:
        print_test_result("Get All Turfs", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_get_single_turf():
    """Test get single turf by ID"""
    if not turf_id:
        print_test_result("Get Single Turf", False, "No turf ID available")
        return False
    
    response, error = make_request("GET", f"/turfs/{turf_id}")
    
    if error:
        print_test_result("Get Single Turf", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Get Single Turf", True, f"Turf: {data.get('name')}")
        return True
    else:
        print_test_result("Get Single Turf", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_update_turf():
    """Test turf update by owner"""
    if not owner_token or not turf_id:
        print_test_result("Update Turf", False, "No owner token or turf ID available")
        return False
    
    update_data = {
        "pricePerHour": 175.0,
        "pricingReason": "Updated pricing for premium facilities"
    }
    
    headers = {"Authorization": f"Bearer {owner_token}"}
    response, error = make_request("PUT", f"/turfs/{turf_id}", update_data, headers)
    
    if error:
        print_test_result("Update Turf", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Update Turf", True, f"Turf updated, new price: {data.get('pricePerHour')}")
        return True
    else:
        print_test_result("Update Turf", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_create_staff():
    """Test staff creation by owner"""
    global staff_id
    
    if not owner_token:
        print_test_result("Create Staff", False, "No owner token available")
        return False
    
    headers = {"Authorization": f"Bearer {owner_token}"}
    response, error = make_request("POST", "/staff", STAFF_CREDENTIALS, headers)
    
    if error:
        print_test_result("Create Staff", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200 or response.status_code == 201:
        data = response.json()
        staff_id = data.get('id')
        print_test_result("Create Staff", True, f"Staff created with ID: {staff_id}")
        return True
    elif response.status_code == 400 and "already registered" in response.text:
        print_test_result("Create Staff", True, "Staff already exists (expected)")
        return True
    else:
        print_test_result("Create Staff", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_get_my_staff():
    """Test get owner's staff"""
    if not owner_token:
        print_test_result("Get My Staff", False, "No owner token available")
        return False
    
    headers = {"Authorization": f"Bearer {owner_token}"}
    response, error = make_request("GET", "/staff/my-staff", headers=headers)
    
    if error:
        print_test_result("Get My Staff", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Get My Staff", True, f"Found {len(data)} staff members")
        return True
    else:
        print_test_result("Get My Staff", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_auth_login_staff():
    """Test staff login"""
    global staff_token
    
    login_data = {
        "email": STAFF_CREDENTIALS["email"],
        "password": STAFF_CREDENTIALS["password"]
    }
    
    response, error = make_request("POST", "/auth/login", login_data)
    if error:
        print_test_result("Staff Login", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        if 'token' in data:
            staff_token = data['token']
            print_test_result("Staff Login", True, f"Staff logged in with role: {data.get('role')}")
            return True
        else:
            print_test_result("Staff Login", False, "No token in response")
            return False
    else:
        print_test_result("Staff Login", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_get_owner_turfs_staff():
    """Test staff accessing owner's turfs"""
    if not staff_token:
        print_test_result("Get Owner Turfs (Staff)", False, "No staff token available")
        return False
    
    headers = {"Authorization": f"Bearer {staff_token}"}
    response, error = make_request("GET", "/turfs/owner-turfs", headers=headers)
    
    if error:
        print_test_result("Get Owner Turfs (Staff)", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Get Owner Turfs (Staff)", True, f"Staff can see {len(data)} owner turfs")
        return True
    else:
        print_test_result("Get Owner Turfs (Staff)", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_create_booking_customer():
    """Test booking creation by customer"""
    global booking_id
    
    if not customer_token or not turf_id:
        print_test_result("Create Booking (Customer)", False, "No customer token or turf ID available")
        return False
    
    # Use tomorrow's date
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    
    booking_data = {
        "turfId": turf_id,
        "customerName": CUSTOMER_CREDENTIALS["name"],
        "customerPhone": CUSTOMER_CREDENTIALS["phone"],
        "date": tomorrow,
        "startTime": "10:00",
        "endTime": "12:00",
        "paymentMethod": "online"
    }
    
    headers = {"Authorization": f"Bearer {customer_token}"}
    response, error = make_request("POST", "/bookings", booking_data, headers)
    
    if error:
        print_test_result("Create Booking (Customer)", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200 or response.status_code == 201:
        data = response.json()
        booking_id = data.get('id')
        print_test_result("Create Booking (Customer)", True, f"Booking created with ID: {booking_id}, Price: {data.get('finalPrice')}")
        return True
    else:
        print_test_result("Create Booking (Customer)", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_create_booking_staff():
    """Test booking creation by staff with discount"""
    if not staff_token or not turf_id:
        print_test_result("Create Booking (Staff)", False, "No staff token or turf ID available")
        return False
    
    # Use tomorrow's date, different time slot
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    
    booking_data = {
        "turfId": turf_id,
        "customerName": "Walk-in Customer",
        "customerPhone": "9988776655",
        "date": tomorrow,
        "startTime": "14:00",
        "endTime": "16:00",
        "paymentMethod": "cash",
        "discount": 50.0,
        "discountReason": "Staff discount for regular customer"
    }
    
    headers = {"Authorization": f"Bearer {staff_token}"}
    response, error = make_request("POST", "/bookings", booking_data, headers)
    
    if error:
        print_test_result("Create Booking (Staff)", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200 or response.status_code == 201:
        data = response.json()
        print_test_result("Create Booking (Staff)", True, f"Staff booking created, Final Price: {data.get('finalPrice')} (Discount: {data.get('discount')})")
        return True
    else:
        print_test_result("Create Booking (Staff)", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_get_customer_bookings():
    """Test get customer bookings"""
    if not customer_token:
        print_test_result("Get Customer Bookings", False, "No customer token available")
        return False
    
    headers = {"Authorization": f"Bearer {customer_token}"}
    response, error = make_request("GET", "/bookings/my-bookings", headers=headers)
    
    if error:
        print_test_result("Get Customer Bookings", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Get Customer Bookings", True, f"Customer has {len(data)} bookings")
        return True
    else:
        print_test_result("Get Customer Bookings", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_get_owner_bookings():
    """Test get owner bookings"""
    if not owner_token:
        print_test_result("Get Owner Bookings", False, "No owner token available")
        return False
    
    headers = {"Authorization": f"Bearer {owner_token}"}
    response, error = make_request("GET", "/bookings/my-bookings", headers=headers)
    
    if error:
        print_test_result("Get Owner Bookings", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Get Owner Bookings", True, f"Owner can see {len(data)} total bookings")
        return True
    else:
        print_test_result("Get Owner Bookings", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_get_staff_bookings():
    """Test get staff bookings"""
    if not staff_token:
        print_test_result("Get Staff Bookings", False, "No staff token available")
        return False
    
    headers = {"Authorization": f"Bearer {staff_token}"}
    response, error = make_request("GET", "/bookings/my-bookings", headers=headers)
    
    if error:
        print_test_result("Get Staff Bookings", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Get Staff Bookings", True, f"Staff can see {len(data)} bookings")
        return True
    else:
        print_test_result("Get Staff Bookings", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_check_availability():
    """Test turf availability check"""
    if not turf_id:
        print_test_result("Check Availability", False, "No turf ID available")
        return False
    
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    params = {"date": tomorrow}
    
    response, error = make_request("GET", f"/turfs/{turf_id}/availability", params=params)
    
    if error:
        print_test_result("Check Availability", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        booked_slots = data.get('bookedSlots', [])
        print_test_result("Check Availability", True, f"Found {len(booked_slots)} booked slots for {tomorrow}")
        return True
    else:
        print_test_result("Check Availability", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_daily_report():
    """Test daily report for owner"""
    if not owner_token:
        print_test_result("Daily Report", False, "No owner token available")
        return False
    
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    params = {"date": tomorrow}
    headers = {"Authorization": f"Bearer {owner_token}"}
    
    response, error = make_request("GET", "/reports/daily", headers=headers, params=params)
    
    if error:
        print_test_result("Daily Report", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Daily Report", True, f"Daily report: {data.get('totalBookings')} bookings, Revenue: {data.get('totalRevenue')}")
        return True
    else:
        print_test_result("Daily Report", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def test_monthly_report():
    """Test monthly report for owner"""
    if not owner_token:
        print_test_result("Monthly Report", False, "No owner token available")
        return False
    
    current_date = datetime.now()
    params = {"month": current_date.month, "year": current_date.year}
    headers = {"Authorization": f"Bearer {owner_token}"}
    
    response, error = make_request("GET", "/reports/monthly", headers=headers, params=params)
    
    if error:
        print_test_result("Monthly Report", False, f"Request failed: {error}")
        return False
    
    if response.status_code == 200:
        data = response.json()
        print_test_result("Monthly Report", True, f"Monthly report: {data.get('totalBookings')} bookings, Revenue: {data.get('totalRevenue')}")
        return True
    else:
        print_test_result("Monthly Report", False, f"Status: {response.status_code}, Response: {response.text}")
        return False

def run_all_tests():
    """Run all backend API tests in sequence"""
    print("=" * 80)
    print("TURF BOOKING APPLICATION - BACKEND API TESTING")
    print("=" * 80)
    print(f"Testing Backend URL: {BACKEND_URL}")
    print()
    
    # Track test results
    test_results = []
    
    # 1. Authentication Tests
    print("🔐 AUTHENTICATION TESTS")
    print("-" * 40)
    test_results.append(("Owner Registration", test_auth_register_owner()))
    test_results.append(("Customer Registration", test_auth_register_customer()))
    test_results.append(("Owner Login", test_auth_login_owner()))
    test_results.append(("Customer Login", test_auth_login_customer()))
    test_results.append(("Get Current User", test_auth_me()))
    
    # 2. Turf Management Tests
    print("🏟️ TURF MANAGEMENT TESTS")
    print("-" * 40)
    test_results.append(("Create Turf", test_create_turf()))
    test_results.append(("Get My Turfs", test_get_my_turfs()))
    test_results.append(("Get All Turfs", test_get_all_turfs()))
    test_results.append(("Get Single Turf", test_get_single_turf()))
    test_results.append(("Update Turf", test_update_turf()))
    
    # 3. Staff Management Tests
    print("👥 STAFF MANAGEMENT TESTS")
    print("-" * 40)
    test_results.append(("Create Staff", test_create_staff()))
    test_results.append(("Get My Staff", test_get_my_staff()))
    test_results.append(("Staff Login", test_auth_login_staff()))
    test_results.append(("Get Owner Turfs (Staff)", test_get_owner_turfs_staff()))
    
    # 4. Booking System Tests
    print("📅 BOOKING SYSTEM TESTS")
    print("-" * 40)
    test_results.append(("Create Booking (Customer)", test_create_booking_customer()))
    test_results.append(("Create Booking (Staff)", test_create_booking_staff()))
    test_results.append(("Get Customer Bookings", test_get_customer_bookings()))
    test_results.append(("Get Owner Bookings", test_get_owner_bookings()))
    test_results.append(("Get Staff Bookings", test_get_staff_bookings()))
    test_results.append(("Check Availability", test_check_availability()))
    
    # 5. Reports Tests
    print("📊 REPORTS TESTS")
    print("-" * 40)
    test_results.append(("Daily Report", test_daily_report()))
    test_results.append(("Monthly Report", test_monthly_report()))
    
    # Summary
    print("=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for _, result in test_results if result)
    total = len(test_results)
    
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    print()
    
    # List failed tests
    failed_tests = [name for name, result in test_results if not result]
    if failed_tests:
        print("❌ FAILED TESTS:")
        for test_name in failed_tests:
            print(f"   - {test_name}")
    else:
        print("🎉 ALL TESTS PASSED!")
    
    print("=" * 80)
    
    return passed == total

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)