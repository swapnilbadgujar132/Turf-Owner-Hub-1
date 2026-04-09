#!/usr/bin/env python3
"""
Additional Backend Tests - Role-based Access Control and Edge Cases
"""

import requests
import json

BACKEND_URL = "https://turf-owner-hub-1.preview.emergentagent.com/api"

def test_unauthorized_access():
    """Test that endpoints properly reject unauthorized access"""
    print("🔒 TESTING UNAUTHORIZED ACCESS")
    print("-" * 40)
    
    # Test accessing owner endpoints without token
    response = requests.get(f"{BACKEND_URL}/turfs/my-turfs")
    success = response.status_code == 401 or response.status_code == 403
    print(f"{'✅' if success else '❌'} Access my-turfs without token: {response.status_code}")
    
    # Test accessing reports without token
    response = requests.get(f"{BACKEND_URL}/reports/daily?date=2026-04-10")
    success = response.status_code == 401 or response.status_code == 403
    print(f"{'✅' if success else '❌'} Access reports without token: {response.status_code}")
    
    print()

def test_customer_access_restrictions():
    """Test that customers can't access owner/staff endpoints"""
    print("👤 TESTING CUSTOMER ACCESS RESTRICTIONS")
    print("-" * 40)
    
    # Login as customer
    login_data = {"email": "customer@test.com", "password": "customer123"}
    response = requests.post(f"{BACKEND_URL}/auth/login", json=login_data)
    
    if response.status_code == 200:
        token = response.json()['token']
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to create turf (should fail)
        turf_data = {"name": "Test", "description": "Test", "location": "Test", "pricePerHour": 100}
        response = requests.post(f"{BACKEND_URL}/turfs", json=turf_data, headers=headers)
        success = response.status_code == 403
        print(f"{'✅' if success else '❌'} Customer create turf blocked: {response.status_code}")
        
        # Try to create staff (should fail)
        staff_data = {"email": "test@test.com", "password": "test123", "name": "Test", "phone": "123"}
        response = requests.post(f"{BACKEND_URL}/staff", json=staff_data, headers=headers)
        success = response.status_code == 403
        print(f"{'✅' if success else '❌'} Customer create staff blocked: {response.status_code}")
        
        # Try to access reports (should fail)
        response = requests.get(f"{BACKEND_URL}/reports/daily?date=2026-04-10", headers=headers)
        success = response.status_code == 403
        print(f"{'✅' if success else '❌'} Customer access reports blocked: {response.status_code}")
    
    print()

def test_booking_overlap_prevention():
    """Test that overlapping bookings are prevented"""
    print("📅 TESTING BOOKING OVERLAP PREVENTION")
    print("-" * 40)
    
    # Login as customer
    login_data = {"email": "customer@test.com", "password": "customer123"}
    response = requests.post(f"{BACKEND_URL}/auth/login", json=login_data)
    
    if response.status_code == 200:
        token = response.json()['token']
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get a turf ID
        response = requests.get(f"{BACKEND_URL}/turfs")
        if response.status_code == 200 and response.json():
            turf_id = response.json()[0]['id']
            
            # Create first booking
            booking_data = {
                "turfId": turf_id,
                "customerName": "Test Customer",
                "customerPhone": "1234567890",
                "date": "2026-04-15",
                "startTime": "10:00",
                "endTime": "12:00",
                "paymentMethod": "cash"
            }
            
            response = requests.post(f"{BACKEND_URL}/bookings", json=booking_data, headers=headers)
            first_booking_success = response.status_code in [200, 201]
            print(f"{'✅' if first_booking_success else '❌'} First booking created: {response.status_code}")
            
            # Try to create overlapping booking (should fail)
            overlapping_booking = booking_data.copy()
            overlapping_booking["startTime"] = "11:00"
            overlapping_booking["endTime"] = "13:00"
            
            response = requests.post(f"{BACKEND_URL}/bookings", json=overlapping_booking, headers=headers)
            overlap_blocked = response.status_code == 400
            print(f"{'✅' if overlap_blocked else '❌'} Overlapping booking blocked: {response.status_code}")
            
            if not overlap_blocked:
                print(f"   Response: {response.text}")
    
    print()

def test_invalid_data_handling():
    """Test handling of invalid data"""
    print("⚠️ TESTING INVALID DATA HANDLING")
    print("-" * 40)
    
    # Test invalid login
    response = requests.post(f"{BACKEND_URL}/auth/login", json={"email": "invalid@test.com", "password": "wrong"})
    success = response.status_code == 401
    print(f"{'✅' if success else '❌'} Invalid login rejected: {response.status_code}")
    
    # Test invalid registration (missing fields)
    response = requests.post(f"{BACKEND_URL}/auth/register", json={"email": "test@test.com"})
    success = response.status_code == 422  # Validation error
    print(f"{'✅' if success else '❌'} Invalid registration rejected: {response.status_code}")
    
    # Test invalid turf ID
    response = requests.get(f"{BACKEND_URL}/turfs/invalid-id")
    success = response.status_code in [400, 404]
    print(f"{'✅' if success else '❌'} Invalid turf ID handled: {response.status_code}")
    
    print()

def run_additional_tests():
    """Run all additional tests"""
    print("=" * 80)
    print("ADDITIONAL BACKEND TESTS - SECURITY & EDGE CASES")
    print("=" * 80)
    
    test_unauthorized_access()
    test_customer_access_restrictions()
    test_booking_overlap_prevention()
    test_invalid_data_handling()
    
    print("=" * 80)
    print("ADDITIONAL TESTS COMPLETED")
    print("=" * 80)

if __name__ == "__main__":
    run_additional_tests()