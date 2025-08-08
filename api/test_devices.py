#!/usr/bin/env python3
"""
Test script for device endpoints in the IoT Device Manager API
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_login():
    """Test the login endpoint and return access token"""
    print("🔐 Testing login endpoint...")
    
    login_data = {
        "email": "admin@iotdevices.com",
        "password": "iotadmin123"
    }
    
    response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Login successful!")
        return data['access_token']
    else:
        print(f"❌ Login failed: {response.status_code}")
        print(f"Error: {response.text}")
        return None

def test_add_device(token):
    """Test adding a new device"""
    print("\n📱 Testing add device endpoint...")
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    device_data = {
        "device_id": "DEV-001",
        "device_name": "Temperature Sensor",
        "address": "Building A, Floor 2, Room 201",
        "unique_identity": "AA:BB:CC:DD:EE:FF",
        "description": "IoT temperature sensor for monitoring room temperature"
    }
    
    response = requests.post(f"{BASE_URL}/devices", json=device_data, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Device added successfully!")
        print(f"Device ID: {data['device_id']}")
        print(f"Device Name: {data['device_name']}")
        print(f"Address: {data['address']}")
        print(f"Unique Identity: {data['unique_identity']}")
        print(f"Description: {data['description']}")
        return data['id']
    else:
        print(f"❌ Failed to add device: {response.status_code}")
        print(f"Error: {response.text}")
        return None

def test_get_devices(token):
    """Test getting all devices"""
    print("\n📋 Testing get devices endpoint...")
    
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    response = requests.get(f"{BASE_URL}/devices", headers=headers)
    
    if response.status_code == 200:
        devices = response.json()
        print(f"✅ Retrieved {len(devices)} device(s)!")
        for device in devices:
            print(f"  - {device['device_name']} ({device['device_id']})")
        return devices
    else:
        print(f"❌ Failed to get devices: {response.status_code}")
        print(f"Error: {response.text}")
        return []

def test_get_device_by_id(token, device_id):
    """Test getting a specific device by ID"""
    print(f"\n🔍 Testing get device by ID endpoint (ID: {device_id})...")
    
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    response = requests.get(f"{BASE_URL}/devices/{device_id}", headers=headers)
    
    if response.status_code == 200:
        device = response.json()
        print("✅ Device retrieved successfully!")
        print(f"Device: {device['device_name']} ({device['device_id']})")
        print(f"Address: {device['address']}")
        return device
    else:
        print(f"❌ Failed to get device: {response.status_code}")
        print(f"Error: {response.text}")
        return None

def test_duplicate_device(token):
    """Test adding a device with duplicate device_id"""
    print("\n🚫 Testing duplicate device ID...")
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    device_data = {
        "device_id": "DEV-001",  # Same as previous device
        "device_name": "Humidity Sensor",
        "address": "Building B, Floor 1, Room 101",
        "unique_identity": "11:22:33:44:55:66",
        "description": "IoT humidity sensor"
    }
    
    response = requests.post(f"{BASE_URL}/devices", json=device_data, headers=headers)
    
    if response.status_code == 400:
        print("✅ Duplicate device ID correctly rejected!")
        print(f"Error message: {response.json()['detail']}")
    else:
        print(f"❌ Unexpected response: {response.status_code}")
        print(f"Response: {response.text}")

def test_add_second_device(token):
    """Test adding a second device with different IDs"""
    print("\n📱 Testing add second device...")
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    device_data = {
        "device_id": "DEV-002",
        "device_name": "Humidity Sensor",
        "address": "Building B, Floor 1, Room 101",
        "unique_identity": "11:22:33:44:55:66",
        "description": "IoT humidity sensor for monitoring room humidity"
    }
    
    response = requests.post(f"{BASE_URL}/devices", json=device_data, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Second device added successfully!")
        print(f"Device: {data['device_name']} ({data['device_id']})")
        return data['id']
    else:
        print(f"❌ Failed to add second device: {response.status_code}")
        print(f"Error: {response.text}")
        return None

def main():
    print("🚀 Starting device API tests...\n")
    
    # Test login
    token = test_login()
    if not token:
        print("❌ Cannot proceed without valid token")
        return
    
    # Test adding a device
    device_id = test_add_device(token)
    
    # Test getting all devices
    test_get_devices(token)
    
    # Test getting specific device
    if device_id:
        test_get_device_by_id(token, device_id)
    
    # Test duplicate device ID
    test_duplicate_device(token)
    
    # Test adding second device
    test_add_second_device(token)
    
    # Test getting all devices again
    test_get_devices(token)
    
    print("\n✨ Device API tests completed!")

if __name__ == "__main__":
    main()
