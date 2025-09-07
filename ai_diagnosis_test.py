#!/usr/bin/env python3
"""
Specific AI Integration Test for Plant Disease Diagnosis
Tests the AI functionality with different image formats and approaches
"""

import requests
import json
import base64
import uuid
from PIL import Image
import io
from pathlib import Path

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

def create_simple_plant_image():
    """Create a simple plant image that should work with OpenAI"""
    # Create a more realistic plant image
    img = Image.new('RGB', (400, 400), color='white')
    pixels = img.load()
    
    # Draw a simple leaf shape in green
    for y in range(100, 300):
        for x in range(150, 250):
            # Create a leaf-like shape
            if ((x - 200) ** 2 / 50 + (y - 200) ** 2 / 100) < 1:
                pixels[x, y] = (34, 139, 34)  # Forest green
    
    # Add some brown spots to simulate disease
    for y in range(180, 220):
        for x in range(180, 220):
            if ((x - 200) ** 2 + (y - 200) ** 2) < 400:
                pixels[x, y] = (139, 69, 19)  # Brown spots
    
    return img

def test_ai_diagnosis_formats():
    """Test AI diagnosis with different image formats"""
    print("🔬 Testing AI Diagnosis with Different Image Formats")
    print("=" * 60)
    
    # Create test user first
    user_data = {
        "name": "مختبر الذكاء الاصطناعي",
        "email": "ai.test@example.com"
    }
    
    response = requests.post(f"{BASE_URL}/users", json=user_data)
    if response.status_code != 200:
        print("❌ Failed to create test user")
        return
    
    user_id = response.json()["id"]
    print(f"✅ Created test user: {user_id}")
    
    # Test 1: PNG format
    print("\n--- Test 1: PNG Format ---")
    img = create_simple_plant_image()
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    img_data = buffer.getvalue()
    img_base64 = base64.b64encode(img_data).decode('utf-8')
    
    diagnosis_data = {
        "user_id": user_id,
        "plant_type": "خضروات",
        "image_base64": img_base64  # No data URL prefix
    }
    
    response = requests.post(f"{BASE_URL}/diagnose", json=diagnosis_data, timeout=60)
    print(f"PNG Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"Disease: {result.get('disease_name')}")
        print(f"Confidence: {result.get('confidence')}")
        print("✅ PNG format working")
    else:
        print(f"❌ PNG format failed: {response.text}")
    
    # Test 2: JPEG format with data URL
    print("\n--- Test 2: JPEG with Data URL ---")
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=95)
    img_data = buffer.getvalue()
    img_base64 = base64.b64encode(img_data).decode('utf-8')
    
    diagnosis_data = {
        "user_id": user_id,
        "plant_type": "فواكه",
        "image_base64": f"data:image/jpeg;base64,{img_base64}"
    }
    
    response = requests.post(f"{BASE_URL}/diagnose", json=diagnosis_data, timeout=60)
    print(f"JPEG with Data URL Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"Disease: {result.get('disease_name')}")
        print(f"Confidence: {result.get('confidence')}")
        print("✅ JPEG with data URL working")
    else:
        print(f"❌ JPEG with data URL failed: {response.text}")
    
    # Test 3: JPEG format without data URL
    print("\n--- Test 3: JPEG without Data URL ---")
    diagnosis_data = {
        "user_id": user_id,
        "plant_type": "بقوليات",
        "image_base64": img_base64  # Just base64, no prefix
    }
    
    response = requests.post(f"{BASE_URL}/diagnose", json=diagnosis_data, timeout=60)
    print(f"JPEG without Data URL Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"Disease: {result.get('disease_name')}")
        print(f"Confidence: {result.get('confidence')}")
        print("✅ JPEG without data URL working")
    else:
        print(f"❌ JPEG without data URL failed: {response.text}")

def test_emergent_llm_key():
    """Test if the Emergent LLM key is properly configured"""
    print("\n🔑 Testing Emergent LLM Key Configuration")
    print("=" * 60)
    
    # Check backend .env file
    backend_env_path = Path("/app/backend/.env")
    if backend_env_path.exists():
        with open(backend_env_path, 'r') as f:
            content = f.read()
            if 'EMERGENT_LLM_KEY=' in content:
                # Extract the key (don't print the full key for security)
                for line in content.split('\n'):
                    if line.startswith('EMERGENT_LLM_KEY='):
                        key = line.split('=', 1)[1].strip()
                        if key and len(key) > 10:
                            print(f"✅ Emergent LLM key found (length: {len(key)})")
                            print(f"Key prefix: {key[:15]}...")
                            return True
                        else:
                            print("❌ Emergent LLM key is empty or too short")
                            return False
            else:
                print("❌ Emergent LLM key not found in .env file")
                return False
    else:
        print("❌ Backend .env file not found")
        return False

if __name__ == "__main__":
    # Test key configuration first
    key_ok = test_emergent_llm_key()
    
    if key_ok:
        # Test AI diagnosis with different formats
        test_ai_diagnosis_formats()
    else:
        print("⚠️ Cannot test AI diagnosis without proper key configuration")