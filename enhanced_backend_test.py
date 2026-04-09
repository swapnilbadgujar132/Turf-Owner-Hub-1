#!/usr/bin/env python3
"""
Enhanced Backend API Testing for Turf Booking System
Focused testing for the enhanced endpoints as requested in the review.
"""

import requests
import json
import sys
from datetime import datetime, timedelta

# API Configuration
BASE_URL = "https://turf-owner-hub-1.preview.emergentagent.com/api"

# Test credentials
TEST_CREDENTIALS = {
    "owner": {
        "email": "owner@test.com",
        "password": "owner123",
        "name": "Test Owner",
        "phone": "9876543210",
        "role": "owner"
    },
    "staff": {
        "email": "staff@test.com", 
        "password": "staff123",
        "name": "Test Staff",
        "phone": "9876543211",
        "role": "staff"
    },
    "customer": {
        "email": "customer@test.com",
        "password": "customer123", 
        "name": "Test Customer",
        "phone": "9876543212",
        "role": "customer"
    }
}

class EnhancedEndpointTester:
    def __init__(self):
        self.tokens = {}
        self.turf_id = None
        self.staff_owner_id = None
        self.test_results = []
        
    def log(self, message, level="INFO"):
        print(f"[{level}] {message}")
        
    def add_result(self, test_name, success, details=""):
        self.test_results.append((test_name, success, details))
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"   {details}")
        print()
        
    def setup_users(self):
        """Setup test users by registering/logging in"""
        self.log("\n=== SETTING UP TEST USERS ===")
        
        # Setup owner first
        if not self.register_or_login("owner"):
            return False
            
        # Setup staff with owner ID
        if not self.register_or_login("staff"):
            return False
            
        # Setup customer
        if not self.register_or_login("customer"):
            return False
            
        return True
        
    def register_or_login(self, user_type):
        """Register or login a user"""
        user_data = TEST_CREDENTIALS[user_type].copy()
        
        # Add ownerId for staff
        if user_type == "staff" and self.staff_owner_id:
            user_data["ownerId"] = self.staff_owner_id
            
        # Try registration first
        response = requests.post(f"{BASE_URL}/auth/register", json=user_data)
        
        if response.status_code == 200:
            data = response.json()
            self.tokens[user_type] = data["token"]
            if user_type == "owner":
                self.staff_owner_id = data["id"]
            self.log(f"✅ {user_type.title()} registered successfully")
            return True
        elif response.status_code == 400 and "already registered" in response.text:
            # User exists, try login
            credentials = {
                "email": user_data["email"],
                "password": user_data["password"]
            }
            
            response = requests.post(f"{BASE_URL}/auth/login", json=credentials)
            
            if response.status_code == 200:
                data = response.json()
                self.tokens[user_type] = data["token"]
                if user_type == "owner":
                    self.staff_owner_id = data["id"]
                self.log(f"✅ {user_type.title()} logged in successfully")
                return True
            else:
                self.log(f"❌ Failed to login {user_type}: {response.status_code} - {response.text}", "ERROR")
                return False
        else:
            self.log(f"❌ Failed to register {user_type}: {response.status_code} - {response.text}", "ERROR")
            return False
            
    def get_headers(self, user_type):
        """Get authorization headers for user"""
        if user_type not in self.tokens:
            return {}
        return {"Authorization": f"Bearer {self.tokens[user_type]}"}
        
    def create_test_turf(self):
        """Create a test turf for testing"""
        turf_data = {
            "name": "Enhanced Test Turf",
            "description": "A premium turf for enhanced endpoint testing",
            "location": {
                "address": "123 Enhanced Street",
                "city": "Test City", 
                "state": "Test State",
                "pincode": "123456",
                "latitude": 12.9716,
                "longitude": 77.5946
            },
            "images": ["https://example.com/turf1.jpg"],
            "pricePerHour": 500.0,
            "advancePayment": 150.0,
            "pricingReason": "Premium location with all amenities",
            "amenities": ["Parking", "Washroom", "Drinking Water", "Lighting"],
            "operatingHours": {"start": "06:00", "end": "23:00"}
        }
        
        response = requests.post(
            f"{BASE_URL}/turfs",
            json=turf_data,
            headers=self.get_headers("owner")
        )
        
        if response.status_code == 200:
            data = response.json()
            self.turf_id = data["id"]
            self.log(f"✅ Test turf created with ID: {self.turf_id}")
            return True
        else:
            self.log(f"❌ Failed to create turf: {response.status_code} - {response.text}", "ERROR")
            return False
            
    def test_slot_available_endpoint(self):
        """Test GET /api/slots/available/{turf_id}?date=2025-07-20"""
        if not self.turf_id:
            self.add_result("GET /api/slots/available/{turf_id}", False, "No turf ID available")
            return False
            
        test_date = "2025-07-20"
        response = requests.get(f"{BASE_URL}/slots/available/{self.turf_id}?date={test_date}")
        
        if response.status_code == 200:
            data = response.json()
            slots_count = len(data.get('slots', []))
            self.add_result("GET /api/slots/available/{turf_id}", True, f"Retrieved {slots_count} time slots for {test_date}")
            return True
        else:
            self.add_result("GET /api/slots/available/{turf_id}", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    def test_slot_lock_endpoint(self):
        """Test POST /api/slots/lock"""
        if not self.turf_id:
            self.add_result("POST /api/slots/lock", False, "No turf ID available")
            return False
            
        lock_data = {
            "turfId": self.turf_id,
            "slots": [
                {
                    "date": "2025-07-20",
                    "startTime": "10:00",
                    "endTime": "11:00"
                },
                {
                    "date": "2025-07-20", 
                    "startTime": "11:00",
                    "endTime": "12:00"
                }
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/slots/lock",
            json=lock_data,
            headers=self.get_headers("customer")
        )
        
        if response.status_code == 200:
            data = response.json()
            locked_count = len(data.get('lockedSlots', []))
            self.add_result("POST /api/slots/lock", True, f"Successfully locked {locked_count} slots")
            return True
        else:
            self.add_result("POST /api/slots/lock", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    def test_staff_my_staff_endpoint(self):
        """Test GET /api/staff/my-staff (with owner token)"""
        response = requests.get(
            f"{BASE_URL}/staff/my-staff",
            headers=self.get_headers("owner")
        )
        
        if response.status_code == 200:
            data = response.json()
            staff_count = len(data)
            self.add_result("GET /api/staff/my-staff", True, f"Owner retrieved {staff_count} staff members")
            return True
        else:
            self.add_result("GET /api/staff/my-staff", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    def test_turfs_my_turfs_endpoint(self):
        """Test GET /api/turfs/my-turfs (with owner token)"""
        response = requests.get(
            f"{BASE_URL}/turfs/my-turfs", 
            headers=self.get_headers("owner")
        )
        
        if response.status_code == 200:
            data = response.json()
            turfs_count = len(data)
            self.add_result("GET /api/turfs/my-turfs", True, f"Owner retrieved {turfs_count} turfs")
            return True
        else:
            self.add_result("GET /api/turfs/my-turfs", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    def test_turfs_owner_turfs_endpoint(self):
        """Test GET /api/turfs/owner-turfs (with staff token)"""
        response = requests.get(
            f"{BASE_URL}/turfs/owner-turfs",
            headers=self.get_headers("staff")
        )
        
        if response.status_code == 200:
            data = response.json()
            turfs_count = len(data)
            self.add_result("GET /api/turfs/owner-turfs", True, f"Staff retrieved {turfs_count} owner turfs")
            return True
        else:
            self.add_result("GET /api/turfs/owner-turfs", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    def test_wallet_balance_endpoint(self):
        """Test GET /api/wallet/balance"""
        response = requests.get(
            f"{BASE_URL}/wallet/balance",
            headers=self.get_headers("customer")
        )
        
        if response.status_code == 200:
            data = response.json()
            balance = data.get('balance', 0)
            self.add_result("GET /api/wallet/balance", True, f"Retrieved wallet balance: ₹{balance}")
            return True
        else:
            self.add_result("GET /api/wallet/balance", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    def test_wallet_transactions_endpoint(self):
        """Test GET /api/wallet/transactions"""
        response = requests.get(
            f"{BASE_URL}/wallet/transactions",
            headers=self.get_headers("customer")
        )
        
        if response.status_code == 200:
            data = response.json()
            transactions_count = len(data)
            self.add_result("GET /api/wallet/transactions", True, f"Retrieved {transactions_count} wallet transactions")
            return True
        else:
            self.add_result("GET /api/wallet/transactions", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    def test_reviews_endpoint(self):
        """Test GET /api/reviews/{turf_id}"""
        if not self.turf_id:
            self.add_result("GET /api/reviews/{turf_id}", False, "No turf ID available")
            return False
            
        response = requests.get(f"{BASE_URL}/reviews/{self.turf_id}")
        
        if response.status_code == 200:
            data = response.json()
            reviews_count = len(data)
            self.add_result("GET /api/reviews/{turf_id}", True, f"Retrieved {reviews_count} reviews for turf")
            return True
        else:
            self.add_result("GET /api/reviews/{turf_id}", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    def run_enhanced_tests(self):
        """Run all enhanced endpoint tests"""
        self.log("🚀 Starting Enhanced Backend Endpoint Testing")
        self.log(f"Base URL: {BASE_URL}")
        
        # Setup users
        if not self.setup_users():
            self.log("❌ Failed to setup test users", "ERROR")
            return False
            
        # Create test turf
        self.log("\n=== CREATING TEST TURF ===")
        if not self.create_test_turf():
            self.log("❌ Failed to create test turf", "ERROR")
            return False
            
        # Run enhanced endpoint tests
        self.log("\n=== TESTING ENHANCED ENDPOINTS ===")
        
        # 1. Slot management endpoints
        self.log("\n--- Slot Management Endpoints ---")
        self.test_slot_available_endpoint()
        self.test_slot_lock_endpoint()
        
        # 2. Staff management endpoints
        self.log("\n--- Staff Management Endpoints ---")
        self.test_staff_my_staff_endpoint()
        self.test_turfs_my_turfs_endpoint()
        self.test_turfs_owner_turfs_endpoint()
        
        # 3. Wallet endpoints
        self.log("\n--- Wallet Endpoints ---")
        self.test_wallet_balance_endpoint()
        self.test_wallet_transactions_endpoint()
        
        # 4. Reviews endpoint
        self.log("\n--- Reviews Endpoint ---")
        self.test_reviews_endpoint()
        
        # Summary
        self.print_summary()
        
        # Return success status
        passed = sum(1 for _, success, _ in self.test_results if success)
        total = len(self.test_results)
        return passed == total
        
    def print_summary(self):
        """Print test summary"""
        self.log("\n" + "="*60)
        self.log("🎯 ENHANCED ENDPOINT TEST SUMMARY")
        self.log("="*60)
        
        passed = sum(1 for _, success, _ in self.test_results if success)
        total = len(self.test_results)
        
        self.log(f"Total Tests: {total}")
        self.log(f"Passed: {passed}")
        self.log(f"Failed: {total - passed}")
        self.log(f"Success Rate: {(passed/total)*100:.1f}%")
        
        # List failed tests
        failed_tests = [(name, details) for name, success, details in self.test_results if not success]
        if failed_tests:
            self.log("\n❌ FAILED ENDPOINTS:")
            for name, details in failed_tests:
                self.log(f"   - {name}: {details}")
        else:
            self.log("\n🎉 ALL ENHANCED ENDPOINTS ARE WORKING!")
        
        self.log("="*60)

if __name__ == "__main__":
    tester = EnhancedEndpointTester()
    success = tester.run_enhanced_tests()
    sys.exit(0 if success else 1)