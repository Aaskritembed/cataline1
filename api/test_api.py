#!/usr/bin/env python3
"""
Simple test script for the IoT Device Manager API
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_login():
    """Test the login endpoint"""
    print("Testing login endpoint...")
    
    login_data = {
        "email": "admin@iotdevices.com",
        "password": "iotadmin123"
    }
    
    response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Login successful!")
        print(f"Access Token: {data['access_token'][:50]}...")
        print(f"Refresh Token: {data['refresh_token'][:50]}...")
        return data['access_token']
    else:
        print(f"❌ Login failed: {response.status_code}")
        print(f"Error: {response.text}")
        return None

def test_me_endpoint(token):
    """Test the /auth/me endpoint"""
    print("\nTesting /auth/me endpoint...")
    
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print("✅ User info retrieved successfully!")
        print(f"User ID: {data['id']}")
        print(f"Email: {data['email']}")
        print(f"Created At: {data['created_at']}")
    else:
        print(f"❌ Failed to get user info: {response.status_code}")
        print(f"Error: {response.text}")

def test_invalid_login():
    """Test login with invalid credentials"""
    print("\nTesting invalid login...")
    
    login_data = {
        "email": "wrong@iotdevices.com",
        "password": "wrongpassword"
    }
    
    response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    
    if response.status_code == 400:
        print("✅ Invalid login correctly rejected!")
        print(f"Error message: {response.json()['detail']}")
    else:
        print(f"❌ Unexpected response: {response.status_code}")

def main():
    print("🚀 Starting API tests...\n")
    
    # Test valid login
    token = test_login()
    
    if token:
        # Test authenticated endpoint
        test_me_endpoint(token)
    
    # Test invalid login
    test_invalid_login()
    
    print("\n✨ Tests completed!")

if __name__ == "__main__":
    main()
