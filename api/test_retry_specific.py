#!/usr/bin/env python3
"""
Specific test for retry mechanism - simulates device offline during deployment
"""

import asyncio
import json
import sys
import os
import time
import paho.mqtt.client as mqtt
from datetime import datetime, timezone

# Add the api directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import (
    async_session, Device, MarketingCampaign, CampaignDevice, 
    CampaignAdvertisement, Advertisement, User,
    create_user, get_user_by_email, create_campaign,
    CampaignCreate, CampaignAdvertisementLink,
    deploy_campaign_to_devices, send_campaign_commands_to_devices,
    mqtt_service, MQTT_BROKER, MQTT_PORT
)
from sqlalchemy import select, delete, text, update

class RetrySpecificTester:
    """Test specifically for retry mechanism when device is offline during deployment"""
    
    def __init__(self):
        self.test_user_email = "retry_specific_test@example.com"
        self.test_device_id = "retry_specific_device"
        self.test_campaign_name = "Retry Specific Test Campaign"
        
    async def cleanup_test_data(self):
        """Clean up test data"""
        async with async_session() as db:
            try:
                result = await db.execute(
                    select(User).where(User.email == self.test_user_email)
                )
                test_user = result.scalar_one_or_none()
                
                if test_user:
                    # Clean up device responses first
                    await db.execute(
                        text("DELETE FROM device_responses WHERE device_id IN (SELECT id FROM devices WHERE owner_id = :user_id)"),
                        {"user_id": test_user.id}
                    )
                    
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
                    print("✅ Cleaned up test data")
                    
            except Exception as e:
                print(f"⚠️  Error during cleanup: {e}")
                await db.rollback()
    
    async def setup_test_data(self):
        """Setup test data with device offline"""
        print("🔧 Setting up test data...")
        
        async with async_session() as db:
            # Create test user
            test_user = await create_user(db, self.test_user_email, "testpassword123")
            print(f"✅ Created test user: {self.test_user_email}")
            
            # Create test device (offline)
            test_device = Device(
                device_id=self.test_device_id,
                device_name="Retry Specific Test Device",
                address="Test Address",
                unique_identity="RETRY_SPECIFIC_MAC",
                description="Device for retry-specific testing",
                owner_id=test_user.id,
                status="offline"  # Explicitly offline
            )
            db.add(test_device)
            await db.flush()
            print(f"✅ Created test device: {self.test_device_id} (status: offline)")
            
            # Create test advertisement
            test_ad = Advertisement(
                user_id=test_user.id,
                title="Retry Specific Test Ad",
                description="Test ad for retry-specific testing",
                google_drive_file_id="retry_specific_file_id",
                public_share_link="https://example.com/retry_specific_ad.mp4",
                file_size=1024000,
                duration="00:00:30",
                resolution="1920x1080",
                status="active"
            )
            db.add(test_ad)
            await db.flush()
            print(f"✅ Created test advertisement: {test_ad.title}")
            
            # Create test campaign
            campaign_data = CampaignCreate(
                name=self.test_campaign_name,
                description="Retry-specific test campaign"
            )
            test_campaign = await create_campaign(db, campaign_data, test_user.id)
            print(f"✅ Created test campaign: {test_campaign.name}")
            
            # Deploy campaign to offline device
            advertisements = [
                CampaignAdvertisementLink(
                    advertisement_id=test_ad.id,
                    play_type="main",
                    priority=1
                )
            ]
            
            await deploy_campaign_to_devices(db, test_campaign.id, [test_device], advertisements)
            test_campaign.status = "active"
            await db.commit()
            
            print(f"✅ Deployed campaign to OFFLINE device (should remain pending)")
            
            return {
                "user": test_user,
                "device": test_device,
                "advertisement": test_ad,
                "campaign": test_campaign
            }
    
    async def check_deployment_status(self):
        """Check deployment status"""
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
                    "deployment_status": campaign_device.deployment_status,
                    "retry_count": campaign_device.retry_count,
                    "last_retry_at": campaign_device.last_retry_at,
                    "next_retry_at": campaign_device.next_retry_at,
                    "device_status": device.status,
                    "last_seen": device.last_seen
                }
                
                print(f"📊 Current Status:")
                print(f"   Deployment Status: {status_info['deployment_status']}")
                print(f"   Retry Count: {status_info['retry_count']}")
                print(f"   Device Status: {status_info['device_status']}")
                print(f"   Last Seen: {status_info['last_seen']}")
                print(f"   Last Retry: {status_info['last_retry_at']}")
                print(f"   Next Retry: {status_info['next_retry_at']}")
                
                return status_info
            else:
                print("❌ No deployment data found")
                return {}
    
    async def attempt_deployment_to_offline_device(self, test_data):
        """Attempt to deploy to offline device (should fail)"""
        print("📋 Attempting deployment to offline device...")
        
        async with async_session() as db:
            deployment_results = await send_campaign_commands_to_devices(
                test_data["campaign"].id,
                [test_data["device"]],
                [CampaignAdvertisementLink(
                    advertisement_id=test_data["advertisement"].id,
                    play_type="main",
                    priority=1
                )],
                db
            )
            
            print(f"📊 Deployment attempt results:")
            for result in deployment_results:
                print(f"   Device: {result['device_name']}")
                for cmd in result['commands']:
                    print(f"   Command Success: {cmd['success']}")
                    if not cmd['success'] and 'error' in cmd:
                        print(f"   Error: {cmd['error']}")
            
            return deployment_results
    
    async def simulate_device_reconnection(self, test_data):
        """Simulate device coming back online"""
        print("🔄 Simulating device reconnection...")
        
        async with async_session() as db:
            # Update device status to online
            await db.execute(
                update(Device)
                .where(Device.id == test_data["device"].id)
                .values(
                    status="online",
                    last_seen=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc)
                )
            )
            await db.commit()
            print("✅ Updated device status to online in database")
            
            # Manually trigger retry logic
            await mqtt_service._retry_pending_deployments(test_data["device"].id, db)
            print("✅ Triggered retry logic")
    
    async def run_retry_specific_test(self):
        """Run the retry-specific test"""
        print("🧪 Starting Retry-Specific Test")
        print("🎯 This test specifically verifies retry mechanism when device is offline during deployment")
        print("=" * 80)
        
        try:
            # Step 1: Initialize MQTT
            print("\n📋 Step 1: Initialize MQTT Connection")
            mqtt_connected = await mqtt_service.connect()
            if not mqtt_connected:
                print("❌ MQTT connection failed")
                return False
            print("✅ MQTT connected")
            
            # Step 2: Setup test data
            print("\n📋 Step 2: Setup Test Data (Device Offline)")
            await self.cleanup_test_data()
            test_data = await self.setup_test_data()
            
            # Step 3: Check initial status
            print("\n📋 Step 3: Check Initial Deployment Status")
            initial_status = await self.check_deployment_status()
            
            # Step 4: Attempt deployment to offline device
            print("\n📋 Step 4: Attempt Deployment to Offline Device")
            deployment_results = await self.attempt_deployment_to_offline_device(test_data)
            await asyncio.sleep(2)
            
            # Step 5: Check status after failed deployment
            print("\n📋 Step 5: Check Status After Failed Deployment")
            after_deployment_status = await self.check_deployment_status()
            
            # Step 6: Simulate device reconnection
            print("\n📋 Step 6: Simulate Device Reconnection")
            await self.simulate_device_reconnection(test_data)
            await asyncio.sleep(5)  # Wait for retry processing
            
            # Step 7: Check final status
            print("\n📋 Step 7: Check Final Status After Retry")
            final_status = await self.check_deployment_status()
            
            # Step 8: Analyze results
            print("\n📋 Step 8: Analyze Results")
            
            success_criteria = [
                initial_status.get('deployment_status') == 'pending',
                after_deployment_status.get('deployment_status') in ['pending', 'failed'],
                final_status.get('retry_count', 0) > 0,
                final_status.get('device_status') == 'online'
            ]
            
            print(f"🎯 Success Criteria:")
            print(f"   ✅ Initial status was pending: {initial_status.get('deployment_status') == 'pending'}")
            print(f"   ✅ Deployment failed/remained pending: {after_deployment_status.get('deployment_status') in ['pending', 'failed']}")
            print(f"   ✅ Retry was triggered: {final_status.get('retry_count', 0) > 0}")
            print(f"   ✅ Device is now online: {final_status.get('device_status') == 'online'}")
            
            success = all(success_criteria)
            return success
            
        except Exception as e:
            print(f"❌ Test failed with error: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            await mqtt_service.disconnect()
            await self.cleanup_test_data()

async def main():
    """Main function"""
    print("🤖 Retry Mechanism Specific Test")
    
    input("\nPress Enter to start the retry-specific test...")
    
    tester = RetrySpecificTester()
    success = await tester.run_retry_specific_test()
    
    if success:
        print("\n🎉 RETRY-SPECIFIC TEST PASSED!")
        print("   The retry mechanism works correctly for offline devices!")
    else:
        print("\n❌ RETRY-SPECIFIC TEST FAILED!")
        print("   Please review the test output above.")

if __name__ == "__main__":
    asyncio.run(main())
