#!/usr/bin/env python3
"""
MongoDB Integration Test for Plant Disease Diagnosis API
Tests database operations, data persistence, and retrieval
"""

import requests
import json
import base64
from PIL import Image
import io
from pathlib import Path
import time

def get_backend_url():
    """Get backend URL from frontend .env file"""
    frontend_env_path = Path("/app/frontend/.env")
    if frontend_env_path.exists():
        with open(frontend_env_path, 'r') as f:
            for line in f:
                if line.startswith('EXPO_PUBLIC_BACKEND_URL='):
                    base_url = line.split('=', 1)[1].strip().strip('"')
                    return f"{base_url}/api"
    return "http://0.0.0.0:8001/api"

BASE_URL = get_backend_url()

def create_test_image():
    """Create a simple test image"""
    img = Image.new('RGB', (300, 300), color='green')
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    img_data = buffer.getvalue()
    return base64.b64encode(img_data).decode('utf-8')

def test_mongodb_operations():
    """Test MongoDB CRUD operations"""
    print("🗄️ Testing MongoDB Integration")
    print("=" * 50)
    
    # Test 1: Create multiple users
    print("\n--- Test 1: Create Multiple Users ---")
    users = []
    user_names = ["فاطمة أحمد", "محمد علي", "سارة محمود"]
    
    for name in user_names:
        user_data = {
            "name": name,
            "email": f"{name.replace(' ', '.')}@example.com"
        }
        
        response = requests.post(f"{BASE_URL}/users", json=user_data)
        if response.status_code == 200:
            user = response.json()
            users.append(user)
            print(f"✅ Created user: {user['name']} (ID: {user['id'][:8]}...)")
        else:
            print(f"❌ Failed to create user: {name}")
    
    # Test 2: Create diagnoses for users
    print(f"\n--- Test 2: Create Diagnoses for {len(users)} Users ---")
    diagnoses = []
    plant_types = ["فواكه", "خضروات", "بقوليات"]
    test_image = create_test_image()
    
    for i, user in enumerate(users):
        diagnosis_data = {
            "user_id": user["id"],
            "plant_type": plant_types[i % len(plant_types)],
            "image_base64": test_image
        }
        
        response = requests.post(f"{BASE_URL}/diagnose", json=diagnosis_data, timeout=30)
        if response.status_code == 200:
            diagnosis = response.json()
            diagnoses.append(diagnosis)
            print(f"✅ Created diagnosis for {user['name']}: {diagnosis['plant_type']}")
        else:
            print(f"❌ Failed to create diagnosis for {user['name']}")
    
    # Test 3: Retrieve user-specific diagnoses
    print(f"\n--- Test 3: Retrieve User-Specific Diagnoses ---")
    for user in users:
        response = requests.get(f"{BASE_URL}/diagnoses/{user['id']}")
        if response.status_code == 200:
            user_diagnoses = response.json()
            print(f"✅ User {user['name']}: {len(user_diagnoses)} diagnoses")
        else:
            print(f"❌ Failed to get diagnoses for {user['name']}")
    
    # Test 4: Retrieve all diagnoses
    print(f"\n--- Test 4: Retrieve All Diagnoses ---")
    response = requests.get(f"{BASE_URL}/diagnoses")
    if response.status_code == 200:
        all_diagnoses = response.json()
        print(f"✅ Total diagnoses in database: {len(all_diagnoses)}")
        
        # Check data integrity
        plant_type_counts = {}
        for diagnosis in all_diagnoses:
            plant_type = diagnosis.get('plant_type', 'unknown')
            plant_type_counts[plant_type] = plant_type_counts.get(plant_type, 0) + 1
        
        print("Plant type distribution:")
        for plant_type, count in plant_type_counts.items():
            print(f"  {plant_type}: {count}")
    else:
        print("❌ Failed to retrieve all diagnoses")
    
    # Test 5: Data persistence check
    print(f"\n--- Test 5: Data Persistence Check ---")
    print("Waiting 2 seconds and re-checking data...")
    time.sleep(2)
    
    response = requests.get(f"{BASE_URL}/diagnoses")
    if response.status_code == 200:
        persistent_diagnoses = response.json()
        if len(persistent_diagnoses) == len(all_diagnoses):
            print("✅ Data persistence verified - all records maintained")
        else:
            print(f"⚠️ Data persistence issue: {len(persistent_diagnoses)} vs {len(all_diagnoses)}")
    
    # Test 6: Delete diagnoses
    print(f"\n--- Test 6: Delete Diagnoses ---")
    deleted_count = 0
    for diagnosis in diagnoses[:2]:  # Delete first 2 diagnoses
        response = requests.delete(f"{BASE_URL}/diagnoses/{diagnosis['id']}")
        if response.status_code == 200:
            deleted_count += 1
            print(f"✅ Deleted diagnosis: {diagnosis['id'][:8]}...")
        else:
            print(f"❌ Failed to delete diagnosis: {diagnosis['id'][:8]}...")
    
    # Verify deletion
    response = requests.get(f"{BASE_URL}/diagnoses")
    if response.status_code == 200:
        remaining_diagnoses = response.json()
        expected_remaining = len(all_diagnoses) - deleted_count
        if len(remaining_diagnoses) == expected_remaining:
            print(f"✅ Deletion verified: {len(remaining_diagnoses)} diagnoses remaining")
        else:
            print(f"⚠️ Deletion issue: expected {expected_remaining}, got {len(remaining_diagnoses)}")
    
    print(f"\n🎯 MongoDB Integration Test Summary:")
    print(f"   Users created: {len(users)}")
    print(f"   Diagnoses created: {len(diagnoses)}")
    print(f"   Diagnoses deleted: {deleted_count}")
    print(f"   Final count: {len(remaining_diagnoses) if 'remaining_diagnoses' in locals() else 'Unknown'}")

if __name__ == "__main__":
    test_mongodb_operations()