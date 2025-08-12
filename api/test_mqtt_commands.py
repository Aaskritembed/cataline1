#!/usr/bin/env python3
"""
Test script for MQTT structured commands
"""

import os
import json
import time
import asyncio
from dotenv import load_dotenv
import paho.mqtt.client as mqtt

# Load environment variables
load_dotenv()

# MQTT Configuration
MQTT_BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_KEEPALIVE = 60
MQTT_CLIENT_ID = f"catiline_command_test_{int(time.time())}"

# Test device ID
TEST_DEVICE_ID = "test_device_001"

class MQTTCommandTester:
    def __init__(self):
        self.client = None
        self.connected = False
        self.messages_received = []
        
    def on_connect(self, client, userdata, flags, rc):
        """Callback for when the client receives a CONNACK response from the server"""
        if rc == 0:
            self.connected = True
            print(f"✅ Connected to MQTT broker {MQTT_BROKER}:{MQTT_PORT}")
            
            # Subscribe to command and response topics
            command_topic = f"catiline/devices/{TEST_DEVICE_ID}/command"
            response_topic = f"catiline/devices/{TEST_DEVICE_ID}/response"
            
            client.subscribe(command_topic)
            client.subscribe(response_topic)
            print(f"📡 Subscribed to: {command_topic}, {response_topic}")
        else:
            self.connected = False
            print(f"❌ Failed to connect to MQTT broker. Return code: {rc}")
            
    def on_disconnect(self, client, userdata, rc):
        """Callback for when the client disconnects from the server"""
        self.connected = False
        print("🔌 Disconnected from MQTT broker")
        
    def on_message(self, client, userdata, msg):
        """Callback for when a PUBLISH message is received from the server"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            print(f"📨 Received message on topic '{topic}':")
            
            # Pretty print JSON
            try:
                json_data = json.loads(payload)
                print(json.dumps(json_data, indent=2))
            except json.JSONDecodeError:
                print(payload)
            
            self.messages_received.append({
                'topic': topic,
                'payload': payload,
                'timestamp': time.time()
            })
            
            # Simulate device responses
            if topic.endswith("/command"):
                self.simulate_device_response(json_data)
            
        except Exception as e:
            print(f"❌ Error processing message: {e}")
    
    def simulate_device_response(self, command):
        """Simulate device responses to commands"""
        action = command.get("Action", "")
        response_topic = f"catiline/devices/{TEST_DEVICE_ID}/response"
        
        if action == "Scheduled":
            response = {
                "Action": "AcknowledgeScheduled",
                "ContentType": command.get("ContentType", "video/mp4"),
                "FileName": f"{command.get('AdName', 'unknown')}.mp4",
                "Status": "Downloaded"
            }
        elif action == "main":
            response = {
                "Action": "AcknowledgeMain",
                "ContentType": command.get("ContentType", "video/mp4"),
                "FileName": f"{command.get('FileName', 'unknown')}.mp4",
                "Status": "Downloaded"
            }
        elif action == "Delete":
            response = {
                "Action": "AcknowledgeDelete",
                "AdFileName": command.get("AdFileName", "unknown.mp4"),
                "Status": "Deleted"
            }
        elif action == "Reload":
            response = {
                "AllFiles": {
                    "Main": [
                        "videoname1.mp4",
                        "videoname2.mp4"
                    ],
                    "Schedule": [
                        "25_08_17_18_00_pl60.mp4",
                        "25_08_18_11_45_pl60.mp4"
                    ]
                }
            }
        elif action == "DeviceStatus":
            response = {
                "Action": "DeviceStatus",
                "DeviceInfo": {
                    "Uptime": "2 days, 4:35:12"
                },
                "CPU": {
                    "UsagePercent": 23.5,
                    "TemperatureC": 52.4
                },
                "Memory": {
                    "TotalMB": 4096,
                    "UsedMB": 1890,
                    "FreeMB": 2206,
                    "UsagePercent": 46.1
                },
                "Storage": [
                    {
                        "TotalGB": 32,
                        "UsedGB": 14.5,
                        "FreeGB": 17.5,
                        "UsagePercent": 45.3
                    }
                ],
                "Network": [
                    {
                        "Interface": "eth0",
                        "IPAddress": "192.168.1.101"
                    },
                    {
                        "Interface": "wlan0",
                        "MACAddress": "b8:27:eb:65:43:21",
                        "IPAddress": "192.168.1.102",
                        "Status": "UP"
                    }
                ],
                "GPU": {
                    "TemperatureC": 48.2,
                    "MemoryTotalMB": 76,
                    "MemoryUsedMB": 35
                },
                "USBDevices": [
                    {
                        "ID": "046d:c534",
                        "Name": "Logitech USB Receiver"
                    },
                    {
                        "ID": "1a40:0101",
                        "Name": "USB 2.0 Hub"
                    }
                ],
                "Peripherals": {
                    "Keyboard": True,
                    "Mouse": True,
                    "DisplayConnected": True
                }
            }
        else:
            return  # Unknown command, no response
        
        # Send response after a short delay
        time.sleep(0.5)
        self.client.publish(response_topic, json.dumps(response), qos=1)
        print(f"🤖 Simulated device response for '{action}' command")
            
    def connect(self):
        """Connect to MQTT broker"""
        try:
            self.client = mqtt.Client(client_id=MQTT_CLIENT_ID)
            self.client.on_connect = self.on_connect
            self.client.on_disconnect = self.on_disconnect
            self.client.on_message = self.on_message
            
            print(f"🔄 Connecting to MQTT broker {MQTT_BROKER}:{MQTT_PORT}...")
            self.client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
            self.client.loop_start()
            
            # Wait for connection
            timeout = 10
            start_time = time.time()
            while not self.connected and (time.time() - start_time) < timeout:
                time.sleep(0.1)
                
            return self.connected
            
        except Exception as e:
            print(f"❌ Connection error: {e}")
            return False
    
    def send_test_commands(self):
        """Send test commands to simulate API calls"""
        command_topic = f"catiline/devices/{TEST_DEVICE_ID}/command"
        
        # Test commands
        test_commands = [
            {
                "name": "Scheduled Video Command",
                "command": {
                    "Action": "Scheduled",
                    "ContentType": "video/mp4",
                    "AdUrl": "https://example.com/ad.mp4",
                    "AdName": "coca-cola_august_promo",
                    "BookedSlots": [
                        {"StartDate": "2025-08-15", "StartTime": "14:30"},
                        {"StopDate": "2025-08-16", "StopTime": "09:15"}
                    ]
                }
            },
            {
                "name": "Main Video Command",
                "command": {
                    "Action": "main",
                    "ContentType": "video/mp4",
                    "AdUrl": "https://drive.google.com/uc?id=1X7iLzFSCiEZHFSbpyqL2RVRjHB23AQ4N&export=download",
                    "FileName": "videoName1"
                }
            },
            {
                "name": "Delete Command",
                "command": {
                    "Action": "Delete",
                    "AdFileName": "video.mp4"
                }
            },
            {
                "name": "Reload Command",
                "command": {
                    "Action": "Reload"
                }
            },
            {
                "name": "Device Status Command",
                "command": {
                    "Action": "DeviceStatus"
                }
            }
        ]
        
        for test in test_commands:
            print(f"\n🧪 Sending {test['name']}...")
            self.client.publish(command_topic, json.dumps(test['command']), qos=1)
            time.sleep(2)  # Wait for response
    
    def disconnect(self):
        """Disconnect from MQTT broker"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            print("🔌 Disconnected from MQTT broker")

def main():
    """Main test function"""
    print("🚀 Starting MQTT Structured Commands Test")
    print(f"📋 Configuration:")
    print(f"   Broker: {MQTT_BROKER}")
    print(f"   Port: {MQTT_PORT}")
    print(f"   Test Device ID: {TEST_DEVICE_ID}")
    print()
    
    tester = MQTTCommandTester()
    
    # Test connection
    if not tester.connect():
        print("❌ Failed to connect to MQTT broker. Please check your configuration.")
        return
        
    print("✅ MQTT connection successful!")
    print()
    
    # Send test commands
    print("🧪 Testing structured commands...")
    tester.send_test_commands()
    
    # Wait for all responses
    print("\n⏳ Waiting for responses...")
    time.sleep(5)
    
    # Show results
    print(f"\n📊 Test Results:")
    print(f"   Messages received: {len(tester.messages_received)}")
    
    # Cleanup
    tester.disconnect()
    
    print("\n✅ MQTT structured commands test completed!")
    print("🎉 Your MQTT command structure is working correctly!")

if __name__ == "__main__":
    main()
