#!/usr/bin/env python3
"""
Test script to verify the device reconnection retry mechanism
"""

import asyncio
import json
import paho.mqtt.client as mqtt
import time
from datetime import datetime
import sys
import os

# Add the api directory to the path so we can import from main.py
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# MQTT Configuration (should match main.py)
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_KEEPALIVE = 60

# Test device configuration
TEST_DEVICE_ID = "test_retry_device"
COMMAND_TOPIC = f"catiline/devices/{TEST_DEVICE_ID}/command"
RESPONSE_TOPIC = f"catiline/devices/{TEST_DEVICE_ID}/response"
STATUS_TOPIC = f"catiline/devices/{TEST_DEVICE_ID}/status"

class DeviceRetryTester:
    def __init__(self):
        self.client = None
        self.connected = False
        self.commands_received = []
        
    def connect(self):
        """Connect to MQTT broker"""
        try:
            self.client = mqtt.Client(client_id=f"retry_tester_{TEST_DEVICE_ID}")
            self.client.on_connect = self._on_connect
            self.client.on_disconnect = self._on_disconnect
            self.client.on_message = self._on_message
            
            print(f"Connecting to MQTT broker {MQTT_BROKER}:{MQTT_PORT}...")
            self.client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
            self.client.loop_start()
            
            # Wait for connection
            timeout = 10
            while not self.connected and timeout > 0:
                time.sleep(0.5)
                timeout -= 0.5
                
            return self.connected
            
        except Exception as e:
            print(f"Failed to connect: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from MQTT broker"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            print("📡 Disconnected from MQTT broker")
    
    def _on_connect(self, client, userdata, flags, rc):
        """Callback for when the client connects to the server"""
        if rc == 0:
            self.connected = True
            print(f"✅ Connected to MQTT broker successfully")
            
            # Subscribe to command topic to receive commands
            self.client.subscribe(COMMAND_TOPIC)
            print(f"📡 Subscribed to: {COMMAND_TOPIC}")
            
        else:
            self.connected = False
            print(f"❌ Failed to connect, return code {rc}")
    
    def _on_disconnect(self, client, userdata, rc):
        """Callback for when the client disconnects from the server"""
        self.connected = False
        print(f"📡 Disconnected from MQTT broker")
    
    def _on_message(self, client, userdata, msg):
        """Handle incoming MQTT messages (commands from server)"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            
            print(f"\n📨 Received command on {topic}:")
            print(f"   Payload: {payload}")
            
            # Parse command
            command = json.loads(payload)
            action = command.get("Action", "Unknown")
            
            # Store received command for verification
            self.commands_received.append({
                "timestamp": datetime.now().isoformat(),
                "action": action,
                "command": command
            })
            
            # Simulate processing the command
            print(f"🔄 Processing {action} command...")
            time.sleep(1)  # Simulate processing time
            
            # Send acknowledgment response
            self.send_command_response(action, command)
            
        except Exception as e:
            print(f"❌ Error processing command: {e}")
    
    def send_device_status(self, status="online"):
        """Send device status update"""
        try:
            status_data = {
                "DeviceId": TEST_DEVICE_ID,
                "Status": status,
                "Timestamp": datetime.now().isoformat(),
                "SystemInfo": {
                    "CPU": "Test CPU",
                    "Memory": "4GB",
                    "Storage": "32GB",
                    "OS": "Test OS"
                }
            }
            
            message = json.dumps(status_data)
            result = self.client.publish(STATUS_TOPIC, message, qos=1)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                print(f"📤 Sent device status: {status}")
            else:
                print(f"❌ Failed to send device status")
                
        except Exception as e:
            print(f"❌ Error sending device status: {e}")
    
    def send_command_response(self, action, original_command):
        """Send response to a received command"""
        try:
            response = {
                "Action": f"Acknowledge{action}",
                "Status": "success",
                "DeviceId": TEST_DEVICE_ID,
                "Timestamp": datetime.now().isoformat(),
                "OriginalCommand": original_command,
                "Message": f"Successfully processed {action} command"
            }
            
            # Add specific response data based on command type
            if action == "Scheduled":
                response["ProcessedSlots"] = original_command.get("BookedSlots", [])
            elif action == "Main":
                response["FileName"] = original_command.get("FileName", "unknown")
                response["ContentType"] = original_command.get("ContentType", "unknown")
            
            message = json.dumps(response)
            result = self.client.publish(RESPONSE_TOPIC, message, qos=1)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                print(f"✅ Sent acknowledgment: {response['Action']}")
            else:
                print(f"❌ Failed to send acknowledgment")
                
        except Exception as e:
            print(f"❌ Error sending response: {e}")

def test_device_reconnection_retry():
    """Test the device reconnection retry mechanism"""
    print("🧪 Starting Device Reconnection Retry Test")
    print("=" * 60)
    
    tester = DeviceRetryTester()
    
    try:
        # Step 1: Connect and announce device as online
        print("\n📋 Step 1: Connect device and announce online status")
        if not tester.connect():
            print("❌ Failed to connect to MQTT broker")
            return False
        
        tester.send_device_status("online")
        print("✅ Device announced as online")
        
        # Step 2: Wait for any initial commands
        print("\n📋 Step 2: Wait for initial commands (10 seconds)")
        time.sleep(10)
        
        initial_commands = len(tester.commands_received)
        print(f"📊 Received {initial_commands} initial commands")
        
        # Step 3: Simulate device going offline
        print("\n📋 Step 3: Simulate device going offline")
        tester.send_device_status("offline")
        tester.disconnect()
        print("📴 Device is now offline")
        
        # Step 4: Wait while offline (simulate downtime)
        print("\n📋 Step 4: Wait while offline (30 seconds)")
        print("   During this time, any campaign deployments should be marked as pending/failed")
        time.sleep(30)
        
        # Step 5: Reconnect and announce online
        print("\n📋 Step 5: Reconnect device and announce online status")
        if not tester.connect():
            print("❌ Failed to reconnect to MQTT broker")
            return False
        
        tester.send_device_status("online")
        print("✅ Device reconnected and announced as online")
        
        # Step 6: Wait for retry commands
        print("\n📋 Step 6: Wait for retry commands (60 seconds)")
        print("   The system should detect reconnection and retry any pending deployments")
        time.sleep(60)
        
        # Step 7: Analyze results
        print("\n📋 Step 7: Analyze test results")
        total_commands = len(tester.commands_received)
        retry_commands = total_commands - initial_commands
        
        print(f"📊 Total commands received: {total_commands}")
        print(f"📊 Commands after reconnection: {retry_commands}")
        
        if retry_commands > 0:
            print("✅ SUCCESS: Device received retry commands after reconnection!")
            print("\n📝 Commands received after reconnection:")
            for i, cmd in enumerate(tester.commands_received[initial_commands:], 1):
                print(f"   {i}. {cmd['action']} at {cmd['timestamp']}")
        else:
            print("⚠️  No retry commands received after reconnection")
            print("   This could mean:")
            print("   - No pending deployments exist for this device")
            print("   - The retry mechanism needs debugging")
            print("   - The device ID doesn't match any registered device")
        
        print("\n📝 All commands received during test:")
        for i, cmd in enumerate(tester.commands_received, 1):
            print(f"   {i}. {cmd['action']} at {cmd['timestamp']}")
        
        return retry_commands > 0
        
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
        return False
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        return False
    finally:
        tester.disconnect()

def main():
    """Main function to run the retry test"""
    print("🤖 Device Reconnection Retry Test")
    print(f"   Test Device ID: {TEST_DEVICE_ID}")
    print(f"   MQTT Broker: {MQTT_BROKER}:{MQTT_PORT}")
    print(f"   Command Topic: {COMMAND_TOPIC}")
    print(f"   Response Topic: {RESPONSE_TOPIC}")
    print(f"   Status Topic: {STATUS_TOPIC}")
    
    print("\n⚠️  IMPORTANT NOTES:")
    print("   1. Make sure the API server is running with the retry mechanism enabled")
    print("   2. Create a device with ID 'test_retry_device' in the system")
    print("   3. Deploy a campaign to this device before running this test")
    print("   4. The test will simulate device offline/online cycle")
    
    input("\nPress Enter to start the test...")
    
    success = test_device_reconnection_retry()
    
    if success:
        print("\n🎉 Test completed successfully!")
        print("   The device reconnection retry mechanism is working correctly.")
    else:
        print("\n❌ Test completed with issues.")
        print("   Please check the retry mechanism implementation.")

if __name__ == "__main__":
    main()
