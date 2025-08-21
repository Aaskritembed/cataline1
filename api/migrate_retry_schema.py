#!/usr/bin/env python3
"""
Database migration script to add retry mechanism columns
"""

import asyncio
import sys
import os
from datetime import datetime, timezone

# Add the api directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import async_session
from sqlalchemy import text

async def migrate_database():
    """Add retry mechanism columns to existing database"""
    print("🔧 Starting database migration for retry mechanism...")
    
    async with async_session() as db:
        try:
            # Check if columns already exist
            print("📋 Checking existing schema...")
            
            # Check devices table columns
            result = await db.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'devices' 
                AND column_name IN ('status', 'last_seen')
            """))
            existing_device_columns = [row[0] for row in result.fetchall()]
            
            # Check campaign_devices table columns  
            result = await db.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'campaign_devices' 
                AND column_name IN ('retry_count', 'last_retry_at', 'next_retry_at')
            """))
            existing_campaign_device_columns = [row[0] for row in result.fetchall()]
            
            print(f"   Existing device columns: {existing_device_columns}")
            print(f"   Existing campaign_device columns: {existing_campaign_device_columns}")
            
            # Add missing columns to devices table
            if 'status' not in existing_device_columns:
                print("➕ Adding 'status' column to devices table...")
                await db.execute(text("""
                    ALTER TABLE devices 
                    ADD COLUMN status VARCHAR DEFAULT 'unknown'
                """))
                print("✅ Added 'status' column")
            else:
                print("✅ 'status' column already exists")
            
            if 'last_seen' not in existing_device_columns:
                print("➕ Adding 'last_seen' column to devices table...")
                await db.execute(text("""
                    ALTER TABLE devices 
                    ADD COLUMN last_seen TIMESTAMP WITH TIME ZONE
                """))
                print("✅ Added 'last_seen' column")
            else:
                print("✅ 'last_seen' column already exists")
            
            # Add missing columns to campaign_devices table
            if 'retry_count' not in existing_campaign_device_columns:
                print("➕ Adding 'retry_count' column to campaign_devices table...")
                await db.execute(text("""
                    ALTER TABLE campaign_devices 
                    ADD COLUMN retry_count INTEGER DEFAULT 0
                """))
                print("✅ Added 'retry_count' column")
            else:
                print("✅ 'retry_count' column already exists")
            
            if 'last_retry_at' not in existing_campaign_device_columns:
                print("➕ Adding 'last_retry_at' column to campaign_devices table...")
                await db.execute(text("""
                    ALTER TABLE campaign_devices 
                    ADD COLUMN last_retry_at TIMESTAMP WITH TIME ZONE
                """))
                print("✅ Added 'last_retry_at' column")
            else:
                print("✅ 'last_retry_at' column already exists")
            
            if 'next_retry_at' not in existing_campaign_device_columns:
                print("➕ Adding 'next_retry_at' column to campaign_devices table...")
                await db.execute(text("""
                    ALTER TABLE campaign_devices 
                    ADD COLUMN next_retry_at TIMESTAMP WITH TIME ZONE
                """))
                print("✅ Added 'next_retry_at' column")
            else:
                print("✅ 'next_retry_at' column already exists")
            
            # Update deployment_status column to allow 'retrying' value
            print("🔄 Updating deployment_status to allow 'retrying' value...")
            # Note: PostgreSQL doesn't have enum constraints by default in this setup,
            # so we just need to make sure the application handles the new status
            
            # Initialize existing devices with default status if they don't have one
            print("🔄 Initializing existing devices with default status...")
            result = await db.execute(text("""
                UPDATE devices 
                SET status = 'unknown' 
                WHERE status IS NULL
            """))
            updated_devices = result.rowcount
            print(f"✅ Updated {updated_devices} devices with default status")
            
            # Initialize existing campaign_devices with default retry_count
            print("🔄 Initializing existing campaign_devices with default retry_count...")
            result = await db.execute(text("""
                UPDATE campaign_devices 
                SET retry_count = 0 
                WHERE retry_count IS NULL
            """))
            updated_campaign_devices = result.rowcount
            print(f"✅ Updated {updated_campaign_devices} campaign_devices with default retry_count")
            
            await db.commit()
            print("✅ Database migration completed successfully!")
            
            # Show final schema
            print("\n📊 Final schema verification:")
            result = await db.execute(text("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = 'devices' 
                AND column_name IN ('status', 'last_seen')
                ORDER BY column_name
            """))
            print("   Devices table columns:")
            for row in result.fetchall():
                print(f"     {row[0]}: {row[1]} (nullable: {row[2]}, default: {row[3]})")
            
            result = await db.execute(text("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = 'campaign_devices' 
                AND column_name IN ('retry_count', 'last_retry_at', 'next_retry_at')
                ORDER BY column_name
            """))
            print("   Campaign_devices table columns:")
            for row in result.fetchall():
                print(f"     {row[0]}: {row[1]} (nullable: {row[2]}, default: {row[3]})")
            
            return True
            
        except Exception as e:
            print(f"❌ Migration failed: {e}")
            await db.rollback()
            import traceback
            traceback.print_exc()
            return False

async def verify_migration():
    """Verify that the migration was successful"""
    print("\n🔍 Verifying migration...")
    
    async with async_session() as db:
        try:
            # Test inserting a device with new columns
            test_device_id = f"migration_test_{int(datetime.now().timestamp())}"
            
            await db.execute(text("""
                INSERT INTO devices (device_id, device_name, address, unique_identity, description, owner_id, status, last_seen)
                VALUES (:device_id, 'Migration Test', 'Test Address', 'TEST_MIGRATION', 'Test device for migration', 1, 'online', NOW())
            """), {"device_id": test_device_id})
            
            # Test inserting a campaign_device with new columns
            await db.execute(text("""
                INSERT INTO campaign_devices (campaign_id, device_id, deployment_status, retry_count, last_retry_at, next_retry_at)
                SELECT 1, d.id, 'pending', 0, NOW(), NOW() + INTERVAL '30 seconds'
                FROM devices d WHERE d.device_id = :device_id
            """), {"device_id": test_device_id})
            
            # Clean up test data
            await db.execute(text("""
                DELETE FROM campaign_devices WHERE device_id IN (
                    SELECT id FROM devices WHERE device_id = :device_id
                )
            """), {"device_id": test_device_id})
            
            await db.execute(text("""
                DELETE FROM devices WHERE device_id = :device_id
            """), {"device_id": test_device_id})
            
            await db.commit()
            print("✅ Migration verification successful!")
            return True
            
        except Exception as e:
            print(f"❌ Migration verification failed: {e}")
            await db.rollback()
            return False

async def main():
    """Main migration function"""
    print("🚀 Database Migration for Device Retry Mechanism")
    print("=" * 60)
    
    print("⚠️  IMPORTANT:")
    print("   This will modify your database schema.")
    print("   Make sure you have a backup before proceeding.")
    
    response = input("\nProceed with migration? (y/N): ")
    if response.lower() != 'y':
        print("Migration cancelled.")
        return
    
    # Run migration
    success = await migrate_database()
    
    if success:
        # Verify migration
        verification_success = await verify_migration()
        
        if verification_success:
            print("\n🎉 Migration completed successfully!")
            print("   The retry mechanism database schema is now ready.")
            print("   You can now run the integration tests.")
        else:
            print("\n⚠️  Migration completed but verification failed.")
            print("   Please check the database manually.")
    else:
        print("\n❌ Migration failed.")
        print("   Please check the error messages above.")

if __name__ == "__main__":
    asyncio.run(main())
