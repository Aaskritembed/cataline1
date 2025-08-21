#!/usr/bin/env python3
"""
Simple MQTT test to verify connection and command sending
"""

import asyncio
import json
import sys
import os
from datetime import datetime

# Add the api directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import mqtt_service, MainCommand

async def test_mqtt_connection():
    """Test MQTT connection and command sending"""
    print("🧪 Testing MQTT Connection and Command Sending")
    print("=" * 60)
    
    try:
        # Test 1: Connect to MQTT
        print("📋 Step 1: Testing MQTT connection...")
        connected = await mqtt_service.connect()
        
        if connected:
            print("✅ MQTT connected successfully")
            print(f"   Connected: {mqtt_service.connected}")
            print(f"   Client: {mqtt_service.client}")
        else:
            print("❌ MQTT connection failed")
            return False
        
        # Test 2: Send a simple command
        print("\n📋 Step 2: Testing command sending...")
        test_device_id = "test_device_123"
        test_command = MainCommand(
            ContentType="video/mp4",
            AdUrl="https://example.com/test_video.mp4",
            FileName="test_video"
        )
        
        print(f"   Device ID: {test_device_id}")
        print(f"   Command: {test_command.dict()}")
        
        success = await mqtt_service.send_main_command(test_device_id, test_command)
        
        if success:
            print("✅ Command sent successfully")
        else:
            print("❌ Command sending failed")
        
        # Test 3: Send raw device command
        print("\n📋 Step 3: Testing raw device command...")
        raw_command = {
            "Action": "Test",
            "Message": "This is a test command",
            "Timestamp": datetime.now().isoformat()
        }
        
        raw_success = await mqtt_service.send_device_command(test_device_id, raw_command)
        
        if raw_success:
            print("✅ Raw command sent successfully")
        else:
            print("❌ Raw command sending failed")
        
        # Test 4: Check connection status
        print("\n📋 Step 4: Checking connection status...")
        print(f"   MQTT Connected: {mqtt_service.connected}")
        print(f"   Client Connected: {mqtt_service.client.is_connected() if mqtt_service.client else 'No client'}")
        
        return success and raw_success
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # Cleanup
        print("\n🔌 Disconnecting MQTT...")
        await mqtt_service.disconnect()

async def main():
    """Main test function"""
    print("🤖 Simple MQTT Connection Test")
    
    success = await test_mqtt_connection()
    
    if success:
        print("\n🎉 MQTT test completed successfully!")
        print("   MQTT connection and command sending are working.")
    else:
        print("\n❌ MQTT test failed.")
        print("   There may be an issue with MQTT connection or command sending.")

if __name__ == "__main__":
    asyncio.run(main())
