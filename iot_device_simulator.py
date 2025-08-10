#!/usr/bin/env python3
"""
IoT Device Simulator - Demonstrates Zero API Quota Downloads
This script simulates how IoT devices would download advertisements
without consuming any Google Drive API quota.
"""

import requests
import time
import os
from datetime import datetime

class IoTDeviceSimulator:
    def __init__(self, api_base_url="http://localhost:8000"):
        self.api_base_url = api_base_url
        self.device_id = f"iot_device_{int(time.time())}"
        self.download_folder = f"downloads_{self.device_id}"
        
        # Create download folder
        os.makedirs(self.download_folder, exist_ok=True)
        print(f"🤖 IoT Device {self.device_id} initialized")
        print(f"📁 Downloads will be saved to: {self.download_folder}")

    def get_available_advertisements(self):
        """Get list of available advertisements - NO API QUOTA USED!"""
        try:
            print("\n📡 Fetching available advertisements...")
            response = requests.get(f"{self.api_base_url}/public/advertisements")
            
            if response.status_code == 200:
                ads = response.json()
                print(f"✅ Found {len(ads)} available advertisements")
                return ads
            else:
                print(f"❌ Failed to fetch advertisements: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Error fetching advertisements: {e}")
            return []

    def download_advertisement(self, ad):
        """Download advertisement video - NO API QUOTA USED!"""
        try:
            print(f"\n⬇️  Downloading: {ad['title']}")
            print(f"🔗 URL: {ad['download_url']}")
            print(f"📦 Size: {self.format_file_size(ad.get('file_size', 0))}")
            
            # Direct HTTP download from Google Drive - NO API AUTHENTICATION!
            response = requests.get(ad['download_url'], stream=True)
            
            if response.status_code == 200:
                filename = f"{ad['id']}_{ad['title'].replace(' ', '_')}.mp4"
                filepath = os.path.join(self.download_folder, filename)
                
                # Download with progress
                total_size = int(response.headers.get('content-length', 0))
                downloaded = 0
                
                with open(filepath, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total_size > 0:
                                progress = (downloaded / total_size) * 100
                                print(f"\r📥 Progress: {progress:.1f}%", end="", flush=True)
                
                print(f"\n✅ Downloaded successfully: {filepath}")
                return True
            else:
                print(f"❌ Download failed: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Download error: {e}")
            return False

    def format_file_size(self, bytes_size):
        """Format file size in human readable format"""
        if bytes_size == 0:
            return "Unknown"
        
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.1f} {unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.1f} TB"

    def simulate_device_operation(self):
        """Simulate typical IoT device operation"""
        print(f"\n🚀 Starting IoT Device Simulation")
        print(f"⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Step 1: Get available advertisements (no quota used)
        advertisements = self.get_available_advertisements()
        
        if not advertisements:
            print("❌ No advertisements available")
            return
        
        # Step 2: Download each advertisement (no quota used)
        successful_downloads = 0
        for ad in advertisements:
            print(f"\n{'='*50}")
            print(f"📺 Advertisement: {ad['title']}")
            print(f"🎯 Priority: {ad['priority']}")
            print(f"📱 Resolution: {ad['resolution']}")
            print(f"⏱️  Duration: {ad['duration']}")
            
            if self.download_advertisement(ad):
                successful_downloads += 1
            
            # Simulate processing time
            time.sleep(1)
        
        # Summary
        print(f"\n{'='*50}")
        print(f"📊 SIMULATION COMPLETE")
        print(f"✅ Successfully downloaded: {successful_downloads}/{len(advertisements)} videos")
        print(f"💰 Google Drive API Quota Used: 0 units")
        print(f"🎉 Total Cost: $0.00")
        print(f"📁 Files saved in: {self.download_folder}")

    def test_single_download(self, ad_id):
        """Test downloading a specific advertisement"""
        try:
            print(f"\n🧪 Testing single download for advertisement ID: {ad_id}")
            response = requests.get(f"{self.api_base_url}/public/advertisements/{ad_id}/download")
            
            if response.status_code == 200:
                ad_info = response.json()
                print(f"📋 Advertisement Info:")
                print(f"   Title: {ad_info['title']}")
                print(f"   Download URL: {ad_info['download_url']}")
                print(f"   Instructions: {ad_info['instructions']['note']}")
                
                # Perform the download
                return self.download_advertisement(ad_info)
            else:
                print(f"❌ Failed to get advertisement info: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Test error: {e}")
            return False

def main():
    print("🤖 Catiline IoT Device Simulator")
    print("=" * 50)
    print("This simulator demonstrates how IoT devices can download")
    print("advertisement videos WITHOUT using Google Drive API quota!")
    print("=" * 50)
    
    # Initialize simulator
    simulator = IoTDeviceSimulator()
    
    # Run simulation
    simulator.simulate_device_operation()
    
    print(f"\n🎯 KEY BENEFITS:")
    print(f"   • Unlimited downloads without API quota")
    print(f"   • No authentication required")
    print(f"   • Direct access to Google's CDN")
    print(f"   • Zero ongoing costs")
    print(f"   • High availability and performance")

if __name__ == "__main__":
    main()
