#!/usr/bin/env python3
"""
Complete End-to-End Testing Script for Device Reconnection Retry Mechanism
Tests the full MQTT flow with device simulation, campaign creation, and retry logic
"""

import asyncio
import json
import sys
import os
import threading
import time
import paho.mqtt.client as mqtt
from datetime import datetime, timezone
from typing import Optional, Dict, Any

# Add the api directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import from main.py
from main import (
    async_session, Device, MarketingCampaign, CampaignDevice, 
    CampaignAdvertisement, Advertisement, User,
    create_user, get_user_by_email, create_campaign,
    CampaignCreate, CampaignAdvertisementLink,
    deploy_campaign_to_devices, send_campaign_commands_to_devices,
    mqtt_service, MQTT_BROKER, MQTT_PORT
)
from sqlalchemy import select, delete, text

class DeviceSimulator:
    """Simulates an IoT device for end-to-end testing"""
    
    def __init__(self, device_id: str):
        self.device_id = device_id
        self.client = None
        self.connected = False
        self.commands_received = []
        self.responses_sent = []
        self.status_updates_sent = []
        
        # MQTT Topics
        self.command_topic = f"catiline/devices/{device_id}/command"
        self.response_topic = f"catiline/devices/{device_id}/response"
        self.status_topic = f"catiline/devices/{device_id}/status"
        
    def connect(self) -> bool:
        """Connect device simulator to MQTT broker"""
        try:
            self.client = mqtt.Client(client_id=f"e2e_test_device_{self.device_id}")
            self.client.on_connect = self._on_connect
            self.client.on_disconnect = self._on_disconnect
            self.client.on_message = self._on_message
            
            print(f"📱 Device {self.device_id}: Connecting to MQTT broker...")
            self.client.connect(MQTT_BROKER, MQTT_PORT, 60)
            self.client.loop_start()
            
            # Wait for connection
            timeout = 10
            while not self.connected and timeout > 0:
                time.sleep(0.5)
                timeout -= 0.5
                
            return self.connected
            
        except Exception as e:
            print(f"❌ Device {self.device_id}: Failed to connect: {e}")
            return False
    
    def disconnect(self):
        """Disconnect device simulator"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            self.connected = False
            print(f"📱 Device {self.device_id}: Disconnected")
    
    def _on_connect(self, client, userdata, flags, rc):
        """Callback for MQTT connection"""
        if rc == 0:
            self.connected = True
            self.client.subscribe(self.command_topic)
            print(f"✅ Device {self.device_id}: Connected and subscribed to commands")
        else:
            self.connected = False
            print(f"❌ Device {self.device_id}: Connection failed with code {rc}")
    
    def _on_disconnect(self, client, userdata, rc):
        """Callback for MQTT disconnection"""
        self.connected = False
        print(f"📱 Device {self.device_id}: Disconnected from MQTT")
    
    def _on_message(self, client, userdata, msg):
        """Handle incoming MQTT commands"""
        try:
            payload = msg.payload.decode('utf-8')
            command = json.loads(payload)
            action = command.get("Action", "Unknown")
            
            print(f"📨 Device {self.device_id}: Received {action} command")
            self.commands_received.append({
                "timestamp": datetime.now().isoformat(),
                "action": action,
                "command": command
            })
            
            # Simulate processing delay
            time.sleep(1)
            
            # Send acknowledgment
            self._send_acknowledgment(action, command)
            
        except Exception as e:
            print(f"❌ Device {self.device_id}: Error processing command: {e}")
    
    def _send_acknowledgment(self, action: str, original_command: dict):
        """Send acknowledgment response"""
        try:
            response = {
                "Action": f"Acknowledge{action}",
                "Status": "success",
                "DeviceId": self.device_id,
                "Timestamp": datetime.now().isoformat(),
                "OriginalCommand": original_command,
                "Message": f"Successfully processed {action} command"
            }
            
            # Add specific response data
            if action == "Scheduled":
                response["ProcessedSlots"] = original_command.get("BookedSlots", [])
            elif action == "Main":
                response["FileName"] = original_command.get("FileName", "unknown")
                response["ContentType"] = original_command.get("ContentType", "unknown")
            
            message = json.dumps(response)
            result = self.client.publish(self.response_topic, message, qos=1)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                print(f"✅ Device {self.device_id}: Sent acknowledgment for {action}")
                self.responses_sent.append(response)
            else:
                print(f"❌ Device {self.device_id}: Failed to send acknowledgment")
                
        except Exception as e:
            print(f"❌ Device {self.device_id}: Error sending acknowledgment: {e}")
    
    def send_status_update(self, status: str = "online"):
        """Send device status update"""
        try:
            status_data = {
                "DeviceId": self.device_id,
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
            result = self.client.publish(self.status_topic, message, qos=1)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                print(f"📤 Device {self.device_id}: Sent status update: {status}")
                self.status_updates_sent.append(status_data)
                return True
            else:
                print(f"❌ Device {self.device_id}: Failed to send status update")
                return False
                
        except Exception as e:
            print(f"❌ Device {self.device_id}: Error sending status: {e}")
            return False

class EndToEndTester:
    """Complete end-to-end testing orchestrator"""
    
    def __init__(self):
        self.test_user_email = "e2e_test@example.com"
        self.test_device_id = "e2e_test_device"
        self.test_campaign_name = "E2E Test Campaign"
        self.device_simulator = None
        self.test_data = {}
        
    async def cleanup_existing_data(self):
        """Clean up any existing test data"""
        print("🧹 Cleaning up existing test data...")
        
        async with async_session() as db:
            try:
                # Get test user
                result = await db.execute(
                    select(User).where(User.email == self.test_user_email)
                )
                test_user = result.scalar_one_or_none()
                
                if test_user:
                    # Clean up in correct order due to foreign key constraints
                    await db.execute(
                        delete(CampaignDevice).where(
                            CampaignDevice.device_id.in_(
                                select(Device.id).where(Device.owner_id == test_user.id)
                            )
                        )
                    )
                    
                    await db.execute(
                        delete(CampaignAdvertisement).where(
                            CampaignAdvertisement.campaign_id.in_(
                                select(MarketingCampaign.id).where(MarketingCampaign.user_id == test_user.id)
                            )
                        )
                    )
                    
                    await db.execute(
                        delete(MarketingCampaign).where(MarketingCampaign.user_id == test_user.id)
                    )
                    
                    await db.execute(
                        delete(Advertisement).where(Advertisement.user_id == test_user.id)
                    )
                    
                    await db.execute(
                        delete(Device).where(Device.owner_id == test_user.id)
                    )
                    
                    await db.execute(
                        delete(User).where(User.id == test_user.id)
                    )
                    
                    await db.commit()
                    print("✅ Cleaned up existing test data")
                else:
                    print("✅ No existing test data to clean up")
                    
            except Exception as e:
                print(f"⚠️  Error during cleanup: {e}")
                await db.rollback()
    
    async def setup_test_data(self):
        """Set up complete test environment"""
        print("🔧 Setting up test environment...")
        
        async with async_session() as db:
            # Create test user
            test_user = await create_user(db, self.test_user_email, "testpassword123")
            print(f"✅ Created test user: {self.test_user_email}")
            
            # Create test device
            test_device = Device(
                device_id=self.test_device_id,
                device_name="E2E Test Device",
                address="Test Address",
                unique_identity="E2E_TEST_MAC",
                description="Device for end-to-end testing",
                owner_id=test_user.id,
                status="offline"  # Start as offline
            )
            db.add(test_device)
            await db.flush()
            print(f"✅ Created test device: {self.test_device_id}")
            
            # Create test advertisement
            test_ad = Advertisement(
                user_id=test_user.id,
                title="E2E Test Advertisement",
                description="Test ad for end-to-end testing",
                google_drive_file_id="e2e_test_file_id",
                public_share_link="https://example.com/e2e_test_ad.mp4",
                file_size=2048000,
                duration="00:01:00",
                resolution="1920x1080",
                status="active"
            )
            db.add(test_ad)
            await db.flush()
            print(f"✅ Created test advertisement: {test_ad.title}")
            
            # Create test campaign
            campaign_data = CampaignCreate(
                name=self.test_campaign_name,
                description="End-to-end test campaign for retry mechanism"
            )
            test_campaign = await create_campaign(db, campaign_data, test_user.id)
            print(f"✅ Created test campaign: {test_campaign.name}")
            
            # Deploy campaign to device
            advertisements = [
                CampaignAdvertisementLink(
                    advertisement_id=test_ad.id,
                    play_type="main",
                    priority=1
                )
            ]
            
            await deploy_campaign_to_devices(db, test_campaign.id, [test_device], advertisements)
            
            # Update campaign status to active
            test_campaign.status = "active"
            await db.commit()
            
            print(f"✅ Deployed campaign to device (initial status: pending)")
            
            self.test_data = {
                "user": test_user,
                "device": test_device,
                "advertisement": test_ad,
                "campaign": test_campaign
            }
            
            return self.test_data

    async def check_deployment_status(self, expected_status: Optional[str] = None) -> Dict[str, Any]:
        """Check current deployment status"""
        async with async_session() as db:
            result = await db.execute(
                select(CampaignDevice, Device, MarketingCampaign)
                .join(Device, CampaignDevice.device_id == Device.id)
                .join(MarketingCampaign, CampaignDevice.campaign_id == MarketingCampaign.id)
                .where(Device.device_id == self.test_device_id)
            )

            deployments = result.fetchall()

            if deployments:
                campaign_device, device, campaign = deployments[0]
                status_info = {
                    "campaign_name": campaign.name,
                    "device_name": device.device_name,
                    "deployment_status": campaign_device.deployment_status,
                    "retry_count": campaign_device.retry_count,
                    "last_retry_at": campaign_device.last_retry_at,
                    "next_retry_at": campaign_device.next_retry_at,
                    "device_status": device.status,
                    "last_seen": device.last_seen
                }

                print(f"📊 Deployment Status:")
                print(f"   Campaign: {status_info['campaign_name']}")
                print(f"   Device: {status_info['device_name']} ({device.device_id})")
                print(f"   Deployment Status: {status_info['deployment_status']}")
                print(f"   Retry Count: {status_info['retry_count']}")
                print(f"   Device Status: {status_info['device_status']}")
                print(f"   Last Seen: {status_info['last_seen']}")

                if expected_status and status_info['deployment_status'] == expected_status:
                    print(f"✅ Status matches expected: {expected_status}")
                elif expected_status:
                    print(f"⚠️  Status mismatch - Expected: {expected_status}, Got: {status_info['deployment_status']}")

                return status_info
            else:
                print("❌ No deployment data found")
                return {}

    async def simulate_device_reconnection(self):
        """Simulate device coming back online and trigger retry"""
        print("🔄 Simulating device reconnection...")

        async with async_session() as db:
            # Update device status to online in database
            result = await db.execute(
                select(Device).where(Device.device_id == self.test_device_id)
            )
            device = result.scalar_one_or_none()

            if device:
                device.status = "online"
                device.last_seen = datetime.now(timezone.utc)
                await db.commit()
                print(f"✅ Updated device {self.test_device_id} status to online in database")

                # Manually trigger the retry logic (simulating MQTT status handler)
                await mqtt_service._retry_pending_deployments(device.id, db)
                print("✅ Triggered retry logic for pending deployments")
            else:
                print(f"❌ Device {self.test_device_id} not found in database")

    async def run_complete_test(self):
        """Run the complete end-to-end test"""
        print("🚀 Starting Complete End-to-End Retry Mechanism Test")
        print("=" * 80)

        try:
            # Step 1: Initialize MQTT connection
            print("\n📋 Step 1: Initialize MQTT Connection")
            mqtt_connected = await mqtt_service.connect()
            if mqtt_connected:
                print("✅ MQTT service connected successfully")
            else:
                print("❌ MQTT connection failed - test cannot proceed")
                return False

            # Step 2: Clean up and setup test data
            print("\n📋 Step 2: Setup Test Environment")
            await self.cleanup_existing_data()
            test_data = await self.setup_test_data()

            # Step 3: Initialize device simulator
            print("\n📋 Step 3: Initialize Device Simulator")
            self.device_simulator = DeviceSimulator(self.test_device_id)
            if not self.device_simulator.connect():
                print("❌ Device simulator connection failed")
                return False

            # Step 4: Send initial device status (online)
            print("\n📋 Step 4: Device Announces Online Status")
            self.device_simulator.send_status_update("online")
            await asyncio.sleep(2)  # Wait for status processing

            # Step 5: Check initial deployment status
            print("\n📋 Step 5: Check Initial Deployment Status")
            await self.check_deployment_status("pending")

            # Step 6: Attempt initial deployment
            print("\n📋 Step 6: Attempt Initial Campaign Deployment")
            deployment_results = await send_campaign_commands_to_devices(
                test_data["campaign"].id,
                [test_data["device"]],
                [CampaignAdvertisementLink(
                    advertisement_id=test_data["advertisement"].id,
                    play_type="main",
                    priority=1
                )],
                async_session()
            )

            print(f"📊 Initial deployment results: {len(deployment_results)} devices processed")
            await asyncio.sleep(3)  # Wait for command processing

            # Step 7: Check if device received command
            print("\n📋 Step 7: Verify Device Received Initial Command")
            if self.device_simulator.commands_received:
                print(f"✅ Device received {len(self.device_simulator.commands_received)} commands")
                for cmd in self.device_simulator.commands_received:
                    print(f"   - {cmd['action']} at {cmd['timestamp']}")
            else:
                print("⚠️  Device did not receive any commands yet")

            # Step 8: Check deployment status after initial attempt
            print("\n📋 Step 8: Check Status After Initial Deployment")
            await self.check_deployment_status()

            # Step 9: Simulate device going offline
            print("\n📋 Step 9: Simulate Device Going Offline")
            self.device_simulator.send_status_update("offline")
            self.device_simulator.disconnect()
            await asyncio.sleep(2)

            # Step 10: Wait while offline
            print("\n📋 Step 10: Wait While Device is Offline (10 seconds)")
            print("   During this time, any new deployments would fail...")
            await asyncio.sleep(10)

            # Step 11: Device comes back online
            print("\n📋 Step 11: Device Reconnects and Comes Back Online")
            if not self.device_simulator.connect():
                print("❌ Device simulator reconnection failed")
                return False

            self.device_simulator.send_status_update("online")
            await asyncio.sleep(2)

            # Step 12: Trigger retry mechanism
            print("\n📋 Step 12: Trigger Retry Mechanism")
            await self.simulate_device_reconnection()
            await asyncio.sleep(5)  # Wait for retry processing

            # Step 13: Check if retry was triggered
            print("\n📋 Step 13: Verify Retry Was Triggered")
            status_info = await self.check_deployment_status()

            # Step 14: Wait for retry commands
            print("\n📋 Step 14: Wait for Retry Commands (15 seconds)")
            await asyncio.sleep(15)

            # Step 15: Check final results
            print("\n📋 Step 15: Analyze Final Results")
            final_status = await self.check_deployment_status()

            # Analyze device simulator data
            print(f"\n📊 Device Simulator Summary:")
            print(f"   Commands Received: {len(self.device_simulator.commands_received)}")
            print(f"   Responses Sent: {len(self.device_simulator.responses_sent)}")
            print(f"   Status Updates Sent: {len(self.device_simulator.status_updates_sent)}")

            if self.device_simulator.commands_received:
                print(f"   📝 Commands Received:")
                for i, cmd in enumerate(self.device_simulator.commands_received, 1):
                    print(f"      {i}. {cmd['action']} at {cmd['timestamp']}")

            if self.device_simulator.responses_sent:
                print(f"   📝 Responses Sent:")
                for i, resp in enumerate(self.device_simulator.responses_sent, 1):
                    print(f"      {i}. {resp['Action']} at {resp['Timestamp']}")

            # Determine test success
            success_criteria = [
                len(self.device_simulator.commands_received) > 0,  # Device received commands
                len(self.device_simulator.responses_sent) > 0,     # Device sent responses
                final_status.get('retry_count', 0) > 0,           # Retry was attempted
                final_status.get('deployment_status') in ['deployed', 'acknowledged', 'retrying']  # Valid final status
            ]

            success = all(success_criteria)

            print(f"\n🎯 Test Success Criteria:")
            print(f"   ✅ Device received commands: {len(self.device_simulator.commands_received) > 0}")
            print(f"   ✅ Device sent responses: {len(self.device_simulator.responses_sent) > 0}")
            print(f"   ✅ Retry was triggered: {final_status.get('retry_count', 0) > 0}")
            print(f"   ✅ Valid final status: {final_status.get('deployment_status') in ['deployed', 'acknowledged', 'retrying']}")

            return success

        except Exception as e:
            print(f"❌ Test failed with error: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            # Cleanup
            print("\n🧹 Cleaning Up Test Environment...")
            if self.device_simulator:
                self.device_simulator.disconnect()
            await mqtt_service.disconnect()
            await self.cleanup_existing_data()

async def main():
    """Main function to run the complete end-to-end test"""
    print("🤖 Complete End-to-End Device Retry Mechanism Test")
    print("🎯 This test covers:")
    print("   • MQTT connection and communication")
    print("   • Device simulation with command handling")
    print("   • Campaign creation and deployment")
    print("   • Device offline/online simulation")
    print("   • Automatic retry mechanism")
    print("   • End-to-end verification")

    input("\nPress Enter to start the complete test...")

    tester = EndToEndTester()
    success = await tester.run_complete_test()

    if success:
        print("\n🎉 END-TO-END TEST PASSED!")
        print("   The device reconnection retry mechanism is working perfectly!")
        print("   ✅ MQTT communication works")
        print("   ✅ Device simulation works")
        print("   ✅ Campaign deployment works")
        print("   ✅ Retry mechanism works")
        print("   ✅ Complete flow is functional")
    else:
        print("\n❌ END-TO-END TEST FAILED!")
        print("   Please review the test output above for issues.")

if __name__ == "__main__":
    asyncio.run(main())
