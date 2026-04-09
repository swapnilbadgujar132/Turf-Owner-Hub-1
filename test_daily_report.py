#!/usr/bin/env python3
"""
Test just the daily report endpoint
"""

import requests
from datetime import datetime, timedelta

BACKEND_URL = "https://turf-owner-hub-1.preview.emergentagent.com/api"

# Login as owner first
login_data = {
    "email": "owner@test.com",
    "password": "owner123"
}

response = requests.post(f"{BACKEND_URL}/auth/login", json=login_data)
if response.status_code == 200:
    token = response.json()['token']
    print(f"✅ Owner login successful")
    
    # Test daily report
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    headers = {"Authorization": f"Bearer {token}"}
    params = {"date": tomorrow}
    
    response = requests.get(f"{BACKEND_URL}/reports/daily", headers=headers, params=params)
    print(f"Daily report status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Daily report working: {data.get('totalBookings')} bookings, Revenue: {data.get('totalRevenue')}")
    else:
        print(f"❌ Daily report failed: {response.text}")
else:
    print(f"❌ Login failed: {response.text}")