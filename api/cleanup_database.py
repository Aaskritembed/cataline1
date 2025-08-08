#!/usr/bin/env python3
"""
Clean up database - remove old nurse records and prepare for IoT theme
"""
import asyncio
import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, delete
from main import User, get_user_by_email

# Load environment variables
load_dotenv()

async def cleanup_database():
    """Remove old nurse records and prepare database for IoT theme"""
    
    # Database setup
    POSTGRES_URI = os.getenv("POSTGRES_URI")
    if not POSTGRES_URI:
        raise ValueError("POSTGRES_URI environment variable is required")
    
    engine = create_async_engine(POSTGRES_URI, echo=True)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as db:
        try:
            print("🧹 Cleaning up database...")
            
            # Remove old nurse record
            nurse_user = await get_user_by_email(db, "nurse@hospital.com")
            if nurse_user:
                await db.delete(nurse_user)
                await db.commit()
                print("✅ Removed old nurse record: nurse@hospital.com")
            else:
                print("ℹ️  No nurse record found to remove")
            
            # Check if new IoT admin user exists
            iot_admin = await get_user_by_email(db, "admin@iotdevices.com")
            if iot_admin:
                print("ℹ️  IoT admin user already exists: admin@iotdevices.com")
            else:
                print("ℹ️  IoT admin user will be created on next server startup")
            
            # List all users
            result = await db.execute(select(User))
            users = result.scalars().all()
            
            print(f"\n📊 Current users in database ({len(users)}):")
            for user in users:
                print(f"  - ID: {user.id}, Email: {user.email}, Created: {user.created_at}")
            
        except Exception as e:
            print(f"❌ Error during cleanup: {e}")
            await db.rollback()
        finally:
            await db.close()
    
    await engine.dispose()
    print("\n✨ Database cleanup completed!")

if __name__ == "__main__":
    asyncio.run(cleanup_database())
