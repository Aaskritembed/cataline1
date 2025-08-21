#!/usr/bin/env python3
"""
Integration test for device reconnection retry mechanism
This test creates a complete scenario with database setup, campaign creation, and device simulation
"""

import asyncio
import json
import sys
import os
from datetime import datetime, timezone

# Add the api directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import from main.py
from main import (
    async_session, Device, MarketingCampaign, CampaignDevice,
    CampaignAdvertisement, Advertisement, User,
    create_user, get_user_by_email, create_campaign,
    CampaignCreate, CampaignAdvertisementLink,
    deploy_campaign_to_devices, send_campaign_commands_to_devices,
    mqtt_service
)
from sqlalchemy import select, delete

class RetryIntegrationTest:
    def __init__(self):
        self.test_user_email = "retry_test@example.com"
        self.test_device_id = "dev001"  # Use same ID as device simulator
        self.test_campaign_name = "Retry Test Campaign"
        
    async def setup_test_data(self):
        """Set up test data in the database"""
        print("🔧 Setting up test data...")
        
        async with async_session() as db:
            # Clean up any existing test data
            await self.cleanup_test_data(db)
            
            # Create test user
            test_user = await get_user_by_email(db, self.test_user_email)
            if not test_user:
                test_user = await create_user(db, self.test_user_email, "testpassword123")
                print(f"✅ Created test user: {self.test_user_email}")
            
            # Create test device
            test_device = Device(
                device_id=self.test_device_id,
                device_name="Retry Test Device",
                address="Test Address",
                unique_identity="TEST_MAC_001",
                description="Device for testing retry mechanism",
                owner_id=test_user.id,
                status="offline"  # Start as offline
            )
            db.add(test_device)
            await db.flush()  # Get the device ID
            print(f"✅ Created test device: {self.test_device_id}")
            
            # Create test advertisement
            test_ad = Advertisement(
                user_id=test_user.id,
                title="Retry Test Ad",
                description="Test advertisement for retry mechanism",
                google_drive_file_id="test_file_id",
                public_share_link="https://example.com/test_ad.mp4",
                file_size=1024000,
                duration="00:00:30",
                resolution="1920x1080",
                status="active"
            )
            db.add(test_ad)
            await db.flush()  # Get the advertisement ID
            print(f"✅ Created test advertisement: {test_ad.title}")
            
            # Create test campaign
            campaign_data = CampaignCreate(
                name=self.test_campaign_name,
                description="Test campaign for retry mechanism"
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
            
            print(f"✅ Deployed campaign to device (status should be 'pending')")
            
            return {
                "user": test_user,
                "device": test_device,
                "advertisement": test_ad,
                "campaign": test_campaign
            }
    
    async def cleanup_test_data(self, db=None):
        """Clean up test data from the database"""
        if db is None:
            async with async_session() as db:
                await self._do_cleanup(db)
        else:
            await self._do_cleanup(db)
    
    async def _do_cleanup(self, db):
        """Perform the actual cleanup"""
        try:
            # Get test user
            result = await db.execute(
                select(User).where(User.email == self.test_user_email)
            )
            test_user = result.scalar_one_or_none()
            
            if test_user:
                # Delete campaign devices
                await db.execute(
                    delete(CampaignDevice).where(
                        CampaignDevice.device_id.in_(
                            select(Device.id).where(Device.owner_id == test_user.id)
                        )
                    )
                )
                
                # Delete campaign advertisements
                await db.execute(
                    delete(CampaignAdvertisement).where(
                        CampaignAdvertisement.campaign_id.in_(
                            select(MarketingCampaign.id).where(MarketingCampaign.user_id == test_user.id)
                        )
                    )
                )
                
                # Delete campaigns
                await db.execute(
                    delete(MarketingCampaign).where(MarketingCampaign.user_id == test_user.id)
                )
                
                # Delete advertisements
                await db.execute(
                    delete(Advertisement).where(Advertisement.user_id == test_user.id)
                )
                
                # Delete devices
                await db.execute(
                    delete(Device).where(Device.owner_id == test_user.id)
                )
                
                # Delete user
                await db.execute(
                    delete(User).where(User.id == test_user.id)
                )
                
                await db.commit()
                print("🧹 Cleaned up test data")
        except Exception as e:
            print(f"⚠️  Error during cleanup: {e}")
    
    async def check_deployment_status(self):
        """Check the current deployment status"""
        async with async_session() as db:
            result = await db.execute(
                select(CampaignDevice, Device, MarketingCampaign)
                .join(Device, CampaignDevice.device_id == Device.id)
                .join(MarketingCampaign, CampaignDevice.campaign_id == MarketingCampaign.id)
                .where(Device.device_id == self.test_device_id)
            )
            
            deployments = result.fetchall()
            
            print(f"\n📊 Current deployment status:")
            for campaign_device, device, campaign in deployments:
                print(f"   Campaign: {campaign.name}")
                print(f"   Device: {device.device_name} ({device.device_id})")
                print(f"   Status: {campaign_device.deployment_status}")
                print(f"   Retry Count: {campaign_device.retry_count}")
                print(f"   Last Retry: {campaign_device.last_retry_at}")
                print(f"   Next Retry: {campaign_device.next_retry_at}")
                print(f"   Device Status: {device.status}")
                print(f"   Last Seen: {device.last_seen}")
            
            return deployments
    
    async def simulate_device_reconnection(self):
        """Simulate device coming back online"""
        print("\n🔄 Simulating device reconnection...")
        
        async with async_session() as db:
            # Update device status to online
            result = await db.execute(
                select(Device).where(Device.device_id == self.test_device_id)
            )
            device = result.scalar_one_or_none()
            
            if device:
                device.status = "online"
                device.last_seen = datetime.now(timezone.utc)
                await db.commit()
                print(f"✅ Updated device {self.test_device_id} status to online")
                
                # Manually trigger the retry logic (simulating what MQTT handler would do)
                from main import mqtt_service
                await mqtt_service._retry_pending_deployments(device.id, db)
                print("✅ Triggered retry logic for pending deployments")
            else:
                print(f"❌ Device {self.test_device_id} not found")
    
    async def run_test(self):
        """Run the complete integration test"""
        print("🧪 Starting Device Retry Integration Test")
        print("=" * 60)

        # Initialize MQTT connection
        print("🔌 Initializing MQTT connection...")
        mqtt_connected = await mqtt_service.connect()
        if mqtt_connected:
            print("✅ MQTT service connected successfully")
        else:
            print("⚠️  MQTT connection failed - commands will fail but retry logic will still be tested")

        try:
            # Step 1: Setup test data
            test_data = await self.setup_test_data()
            
            # Step 2: Check initial deployment status (should be pending)
            print("\n📋 Step 1: Check initial deployment status")
            await self.check_deployment_status()
            
            # Step 3: Wait a bit to simulate time passing
            print("\n📋 Step 2: Wait for initial deployment attempt (10 seconds)")
            await asyncio.sleep(10)
            
            # Step 4: Check status after initial attempt
            print("\n📋 Step 3: Check status after initial deployment attempt")
            deployments = await self.check_deployment_status()
            
            # Step 5: Simulate device reconnection
            print("\n📋 Step 4: Simulate device reconnection")
            await self.simulate_device_reconnection()
            
            # Step 6: Wait for retry to process
            print("\n📋 Step 5: Wait for retry processing (30 seconds)")
            await asyncio.sleep(30)
            
            # Step 7: Check final status
            print("\n📋 Step 6: Check final deployment status")
            final_deployments = await self.check_deployment_status()
            
            # Step 8: Analyze results
            print("\n📋 Step 7: Analyze test results")
            if final_deployments:
                campaign_device, device, campaign = final_deployments[0]
                
                print(f"📊 Final Results:")
                print(f"   Deployment Status: {campaign_device.deployment_status}")
                print(f"   Retry Count: {campaign_device.retry_count}")
                print(f"   Device Status: {device.status}")
                
                if campaign_device.retry_count > 0:
                    print("✅ SUCCESS: Retry mechanism was triggered!")
                    if campaign_device.deployment_status in ["deployed", "acknowledged"]:
                        print("✅ SUCCESS: Deployment was successful after retry!")
                    else:
                        print("⚠️  Retry was attempted but deployment may still be pending")
                else:
                    print("❌ FAILURE: Retry mechanism was not triggered")
                
                return campaign_device.retry_count > 0
            else:
                print("❌ FAILURE: No deployment data found")
                return False
                
        except Exception as e:
            print(f"❌ Test failed with error: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            # Cleanup MQTT connection
            print("\n🔌 Disconnecting MQTT...")
            await mqtt_service.disconnect()

            # Cleanup
            print("🧹 Cleaning up test data...")
            await self.cleanup_test_data()

async def main():
    """Main function to run the integration test"""
    print("🤖 Device Reconnection Retry Integration Test")
    print("\n⚠️  IMPORTANT NOTES:")
    print("   1. This test creates and cleans up its own test data")
    print("   2. Make sure the database is accessible")
    print("   3. The test simulates the complete retry flow")
    
    input("\nPress Enter to start the integration test...")
    
    test = RetryIntegrationTest()
    success = await test.run_test()
    
    if success:
        print("\n🎉 Integration test completed successfully!")
        print("   The device reconnection retry mechanism is working correctly.")
    else:
        print("\n❌ Integration test failed.")
        print("   Please check the retry mechanism implementation.")

if __name__ == "__main__":
    asyncio.run(main())
