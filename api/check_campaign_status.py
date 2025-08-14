#!/usr/bin/env python3
"""
Check current campaign deployment status in database
"""

import asyncio
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database configuration
POSTGRES_URI = os.getenv("POSTGRES_URI")

async def check_campaign_status():
    """Check campaign deployment status"""
    
    # Create async engine
    engine = create_async_engine(POSTGRES_URI)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as db:
        print("🔍 Checking Campaign Deployment Status")
        print("=" * 50)
        
        # Check campaigns
        result = await db.execute(text("""
            SELECT id, name, status, created_at 
            FROM marketing_campaigns 
            ORDER BY created_at DESC 
            LIMIT 5
        """))
        campaigns = result.fetchall()
        
        print("\n📋 Recent Campaigns:")
        for campaign in campaigns:
            print(f"   ID: {campaign.id}, Name: {campaign.name}, Status: {campaign.status}")
        
        # Check campaign devices for the most recent campaign
        if campaigns:
            latest_campaign_id = campaigns[0].id
            print(f"\n🎯 Checking devices for campaign ID {latest_campaign_id}:")
            
            result = await db.execute(text("""
                SELECT 
                    cd.id,
                    cd.device_id,
                    d.device_name,
                    d.device_id as device_identifier,
                    cd.deployment_status,
                    cd.deployed_at,
                    cd.last_response,
                    cd.created_at
                FROM campaign_devices cd
                JOIN devices d ON cd.device_id = d.id
                WHERE cd.campaign_id = :campaign_id
                ORDER BY cd.created_at DESC
            """), {"campaign_id": latest_campaign_id})
            
            campaign_devices = result.fetchall()
            
            if campaign_devices:
                print(f"   Found {len(campaign_devices)} devices:")
                for device in campaign_devices:
                    print(f"     • Device: {device.device_name} ({device.device_identifier})")
                    print(f"       Status: {device.deployment_status}")
                    print(f"       Deployed: {device.deployed_at}")
                    print(f"       Last Response: {device.last_response}")
                    print()
            else:
                print("   No devices found for this campaign")
        
        # Check recent device responses
        print("\n📨 Recent Device Responses:")
        result = await db.execute(text("""
            SELECT
                dr.id,
                d.device_name,
                d.device_id as device_identifier,
                dr.command_type,
                dr.response_data,
                dr.timestamp
            FROM device_responses dr
            JOIN devices d ON dr.device_id = d.id
            ORDER BY dr.timestamp DESC
            LIMIT 10
        """))
        
        responses = result.fetchall()
        
        if responses:
            for response in responses:
                print(f"   • Device: {response.device_name} ({response.device_identifier})")
                print(f"     Command: {response.command_type}")
                print(f"     Response: {response.response_data[:100]}...")
                print(f"     Time: {response.timestamp}")
                print()
        else:
            print("   No device responses found")
        
        # Check devices table
        print("\n📱 Available Devices:")
        result = await db.execute(text("""
            SELECT id, device_name, device_id, status, created_at
            FROM devices
            ORDER BY created_at DESC
            LIMIT 10
        """))
        
        devices = result.fetchall()
        
        for device in devices:
            print(f"   • ID: {device.id}, Name: {device.device_name}")
            print(f"     Device ID: {device.device_id}, Status: {device.status}")
            print()

async def main():
    """Main function"""
    try:
        await check_campaign_status()
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
