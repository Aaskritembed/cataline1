#!/usr/bin/env python3
"""
Simulate device responses to test campaign deployment status updates
"""

import asyncio
import json
import paho.mqtt.client as mqtt
import time
from datetime import datetime

# MQTT Configuration
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_KEEPALIVE = 60

# Device configuration
DEVICE_ID = "dev001"  # The device showing as pending
COMMAND_TOPIC = f"catiline/devices/{DEVICE_ID}/command"
RESPONSE_TOPIC = f"catiline/devices/{DEVICE_ID}/response"
STATUS_TOPIC = f"catiline/devices/{DEVICE_ID}/status"

class DeviceSimulator:
    def __init__(self):
        self.client = None
        self.connected = False
        
    def connect(self):
        """Connect to MQTT broker"""
        try:
            self.client = mqtt.Client(client_id=f"device_simulator_{DEVICE_ID}")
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
    
    def _on_connect(self, client, userdata, flags, rc):
        """Callback for when the client connects to the server"""
        if rc == 0:
            self.connected = True
            print(f"✅ Connected to MQTT broker successfully")
            
            # Subscribe to command topic to receive commands
            self.client.subscribe(COMMAND_TOPIC)
            print(f"📡 Subscribed to: {COMMAND_TOPIC}")
            
            # Send initial device status
            self.send_device_status()
            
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
            
            # Simulate processing the command
            print(f"🔄 Processing {action} command...")
            time.sleep(1)  # Simulate processing time
            
            # Send acknowledgment response
            self.send_command_response(action, command)
            
        except Exception as e:
            print(f"❌ Error processing command: {e}")
    
    def send_device_status(self):
        """Send device status update"""
        try:
            status = {
                "DeviceId": DEVICE_ID,
                "Status": "online",
                "Timestamp": datetime.now().isoformat(),
                "SystemInfo": {
                    "CPU": "ARM Cortex-A72",
                    "Memory": "4GB",
                    "Storage": "32GB",
                    "OS": "Linux"
                }
            }
            
            message = json.dumps(status)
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
            # Create response based on action type
            response = {
                "Action": f"Acknowledge{action}",
                "Status": "success",
                "DeviceId": DEVICE_ID,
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
                print(f"✅ Sent acknowledgment: {response}")
            else:
                print(f"❌ Failed to send acknowledgment")
                
        except Exception as e:
            print(f"❌ Error sending response: {e}")
    
    def disconnect(self):
        """Disconnect from MQTT broker"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            print("📡 Disconnected from MQTT broker")

def main():
    """Main function to run device simulator"""
    print("🤖 Starting Device Simulator")
    print(f"   Device ID: {DEVICE_ID}")
    print(f"   Command Topic: {COMMAND_TOPIC}")
    print(f"   Response Topic: {RESPONSE_TOPIC}")
    print(f"   Status Topic: {STATUS_TOPIC}")
    print("=" * 60)
    
    simulator = DeviceSimulator()
    
    if simulator.connect():
        print("\n🎉 Device simulator is running!")
        print("   - Listening for commands from the campaign deployment")
        print("   - Will automatically acknowledge any received commands")
        print("   - Press Ctrl+C to stop")
        
        try:
            # Keep the simulator running
            while True:
                time.sleep(1)
                
        except KeyboardInterrupt:
            print("\n🛑 Stopping device simulator...")
            simulator.disconnect()
            print("👋 Device simulator stopped")
    else:
        print("❌ Failed to start device simulator")

if __name__ == "__main__":
    main()
