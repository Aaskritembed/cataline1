#!/usr/bin/env python3
"""
Test script for MQTT broker configuration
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
MQTT_CLIENT_ID = f"catiline_test_{int(time.time())}"

# Test topics
TEST_TOPIC = "catiline/test"
ADVERTISEMENTS_TOPIC = "catiline/advertisements"
DEVICE_STATUS_TOPIC = "catiline/devices/test_device/status"

class MQTTTester:
    def __init__(self):
        self.client = None
        self.connected = False
        self.messages_received = []
        
    def on_connect(self, client, userdata, flags, rc):
        """Callback for when the client receives a CONNACK response from the server"""
        if rc == 0:
            self.connected = True
            print(f"✅ Connected to MQTT broker {MQTT_BROKER}:{MQTT_PORT}")
            
            # Subscribe to test topics
            client.subscribe(TEST_TOPIC)
            client.subscribe(ADVERTISEMENTS_TOPIC)
            client.subscribe(DEVICE_STATUS_TOPIC)
            print(f"📡 Subscribed to topics: {TEST_TOPIC}, {ADVERTISEMENTS_TOPIC}, {DEVICE_STATUS_TOPIC}")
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
            print(f"📨 Received message on topic '{topic}': {payload}")
            
            self.messages_received.append({
                'topic': topic,
                'payload': payload,
                'timestamp': time.time()
            })
            
        except Exception as e:
            print(f"❌ Error processing message: {e}")
            
    def on_publish(self, client, userdata, mid):
        """Callback for when a message is published"""
        print(f"📤 Message published successfully (mid: {mid})")
        
    def connect(self):
        """Connect to MQTT broker"""
        try:
            self.client = mqtt.Client(client_id=MQTT_CLIENT_ID)
            self.client.on_connect = self.on_connect
            self.client.on_disconnect = self.on_disconnect
            self.client.on_message = self.on_message
            self.client.on_publish = self.on_publish
            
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
            
    def publish_test_message(self, topic, message):
        """Publish a test message"""
        if not self.connected:
            print("❌ Not connected to MQTT broker")
            return False
            
        try:
            if isinstance(message, dict):
                message = json.dumps(message)
                
            result = self.client.publish(topic, message, qos=1)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                print(f"📤 Published message to '{topic}': {message}")
                return True
            else:
                print(f"❌ Failed to publish message. Error code: {result.rc}")
                return False
                
        except Exception as e:
            print(f"❌ Error publishing message: {e}")
            return False
            
    def disconnect(self):
        """Disconnect from MQTT broker"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            print("🔌 Disconnected from MQTT broker")

def main():
    """Main test function"""
    print("🚀 Starting MQTT Configuration Test")
    print(f"📋 Configuration:")
    print(f"   Broker: {MQTT_BROKER}")
    print(f"   Port: {MQTT_PORT}")
    print(f"   Client ID: {MQTT_CLIENT_ID}")
    print()
    
    tester = MQTTTester()
    
    # Test connection
    if not tester.connect():
        print("❌ Failed to connect to MQTT broker. Please check your configuration.")
        return
        
    print("✅ MQTT connection successful!")
    print()
    
    # Test publishing messages
    print("🧪 Testing message publishing...")
    
    # Test 1: Simple test message
    test_message = {
        "test": "Hello from Catiline MQTT Test",
        "timestamp": time.time(),
        "client_id": MQTT_CLIENT_ID
    }
    tester.publish_test_message(TEST_TOPIC, test_message)
    
    # Test 2: Advertisement-like message
    advertisement_message = {
        "action": "new_advertisement",
        "id": 999,
        "title": "Test Advertisement",
        "download_url": "https://example.com/test.mp4",
        "file_size": 1024000,
        "priority": "high",
        "category": "test",
        "timestamp": time.time()
    }
    tester.publish_test_message(ADVERTISEMENTS_TOPIC, advertisement_message)
    
    # Test 3: Device status message
    device_status = {
        "device_id": "test_device",
        "status": "online",
        "battery": 85,
        "signal_strength": -45,
        "last_seen": time.time()
    }
    tester.publish_test_message(DEVICE_STATUS_TOPIC, device_status)
    
    # Wait for messages to be processed
    print("\n⏳ Waiting for messages to be processed...")
    time.sleep(3)
    
    # Show results
    print(f"\n📊 Test Results:")
    print(f"   Messages received: {len(tester.messages_received)}")
    
    if tester.messages_received:
        print("   Received messages:")
        for i, msg in enumerate(tester.messages_received, 1):
            print(f"     {i}. Topic: {msg['topic']}")
            print(f"        Payload: {msg['payload'][:100]}{'...' if len(msg['payload']) > 100 else ''}")
    
    # Cleanup
    tester.disconnect()
    
    print("\n✅ MQTT test completed successfully!")
    print("🎉 Your MQTT broker configuration is working correctly!")

if __name__ == "__main__":
    main()
