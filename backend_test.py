#!/usr/bin/env python3
"""
Comprehensive Backend Testing for Plant Disease Diagnosis API
Tests all API endpoints, AI integration, MongoDB operations, and error handling
"""

import requests
import json
import base64
import uuid
from datetime import datetime
import os
from pathlib import Path
from PIL import Image
import io

# Load environment variables to get the correct backend URL
def get_backend_url():
    """Get backend URL from frontend .env file"""
    frontend_env_path = Path("/app/frontend/.env")
    if frontend_env_path.exists():
        with open(frontend_env_path, 'r') as f:
            for line in f:
                if line.startswith('EXPO_PUBLIC_BACKEND_URL='):
                    base_url = line.split('=', 1)[1].strip().strip('"')
                    return f"{base_url}/api"
    # Fallback
    return "http://0.0.0.0:8001/api"

BASE_URL = get_backend_url()
print(f"Testing backend at: {BASE_URL}")

class PlantDiagnosisAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.test_user_id = None
        self.test_diagnosis_id = None
        self.session = requests.Session()
        
    def create_test_image_base64(self):
        """Create a test plant image in base64 format"""
        # Create a simple test image (green square representing a plant leaf)
        img = Image.new('RGB', (200, 200), color='green')
        
        # Add some brown spots to simulate disease
        pixels = img.load()
        for i in range(50, 70):
            for j in range(50, 70):
                pixels[i, j] = (139, 69, 19)  # Brown color for disease spots
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG')
        img_data = buffer.getvalue()
        img_base64 = base64.b64encode(img_data).decode('utf-8')
        return f"data:image/jpeg;base64,{img_base64}"
    
    def test_root_endpoint(self):
        """Test GET /api/ - Root endpoint"""
        print("\n=== Testing Root Endpoint ===")
        try:
            response = self.session.get(f"{self.base_url}/")
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.json()}")
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "version" in data:
                    print("✅ Root endpoint working correctly")
                    return True
                else:
                    print("❌ Root endpoint missing expected fields")
                    return False
            else:
                print(f"❌ Root endpoint failed with status {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Root endpoint error: {str(e)}")
            return False
    
    def test_plant_info_endpoint(self):
        """Test GET /api/plant-info - Plant diseases information"""
        print("\n=== Testing Plant Info Endpoint ===")
        try:
            response = self.session.get(f"{self.base_url}/plant-info")
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Plant info keys: {list(data.keys())}")
                
                # Check for Arabic plant types
                expected_types = ["فواكه", "خضروات", "بقوليات"]
                if all(plant_type in data for plant_type in expected_types):
                    print("✅ Plant info endpoint working correctly with Arabic data")
                    return True
                else:
                    print("❌ Plant info missing expected Arabic plant types")
                    return False
            else:
                print(f"❌ Plant info endpoint failed with status {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Plant info endpoint error: {str(e)}")
            return False
    
    def test_user_creation(self):
        """Test POST /api/users - User creation"""
        print("\n=== Testing User Creation ===")
        try:
            user_data = {
                "name": "أحمد محمد",
                "email": "ahmed.mohamed@example.com"
            }
            
            response = self.session.post(
                f"{self.base_url}/users",
                json=user_data,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.json()}")
            
            if response.status_code == 200:
                data = response.json()
                if "id" in data and "name" in data and "email" in data:
                    self.test_user_id = data["id"]
                    print(f"✅ User created successfully with ID: {self.test_user_id}")
                    return True
                else:
                    print("❌ User creation response missing expected fields")
                    return False
            else:
                print(f"❌ User creation failed with status {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ User creation error: {str(e)}")
            return False
    
    def test_get_user(self):
        """Test GET /api/users/{user_id} - Get user"""
        print("\n=== Testing Get User ===")
        if not self.test_user_id:
            print("❌ No test user ID available")
            return False
            
        try:
            response = self.session.get(f"{self.base_url}/users/{self.test_user_id}")
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.json()}")
            
            if response.status_code == 200:
                data = response.json()
                if data["id"] == self.test_user_id:
                    print("✅ Get user working correctly")
                    return True
                else:
                    print("❌ Get user returned wrong user data")
                    return False
            else:
                print(f"❌ Get user failed with status {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Get user error: {str(e)}")
            return False
    
    def test_get_nonexistent_user(self):
        """Test GET /api/users/{user_id} with invalid ID"""
        print("\n=== Testing Get Non-existent User ===")
        try:
            fake_id = str(uuid.uuid4())
            response = self.session.get(f"{self.base_url}/users/{fake_id}")
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 404:
                print("✅ Non-existent user handling working correctly")
                return True
            else:
                print(f"❌ Expected 404 for non-existent user, got {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Get non-existent user error: {str(e)}")
            return False
    
    def test_plant_diagnosis_ai(self):
        """Test POST /api/diagnose - Plant disease diagnosis with AI"""
        print("\n=== Testing Plant Diagnosis with AI ===")
        try:
            # Create test image
            test_image = self.create_test_image_base64()
            
            diagnosis_data = {
                "user_id": self.test_user_id,
                "plant_type": "خضروات",
                "image_base64": test_image
            }
            
            print("Sending diagnosis request to AI...")
            response = self.session.post(
                f"{self.base_url}/diagnose",
                json=diagnosis_data,
                headers={"Content-Type": "application/json"},
                timeout=60  # AI analysis might take time
            )
            
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Diagnosis ID: {data.get('id')}")
                print(f"Disease Name: {data.get('disease_name')}")
                print(f"Confidence: {data.get('confidence')}")
                print(f"Plant Type: {data.get('plant_type')}")
                
                # Store diagnosis ID for later tests
                self.test_diagnosis_id = data.get('id')
                
                # Check required fields
                required_fields = ['id', 'disease_name', 'confidence', 'symptoms', 'treatment', 'prevention']
                if all(field in data for field in required_fields):
                    print("✅ AI diagnosis working correctly")
                    return True
                else:
                    missing_fields = [field for field in required_fields if field not in data]
                    print(f"❌ AI diagnosis missing fields: {missing_fields}")
                    return False
            else:
                print(f"❌ AI diagnosis failed with status {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"Error detail: {error_detail}")
                except:
                    print(f"Error response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ AI diagnosis error: {str(e)}")
            return False
    
    def test_invalid_image_diagnosis(self):
        """Test POST /api/diagnose with invalid image"""
        print("\n=== Testing Invalid Image Diagnosis ===")
        try:
            diagnosis_data = {
                "user_id": self.test_user_id,
                "plant_type": "فواكه",
                "image_base64": "invalid_base64_data"
            }
            
            response = self.session.post(
                f"{self.base_url}/diagnose",
                json=diagnosis_data,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 400:
                print("✅ Invalid image handling working correctly")
                return True
            else:
                print(f"❌ Expected 400 for invalid image, got {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Invalid image test error: {str(e)}")
            return False
    
    def test_get_user_diagnoses(self):
        """Test GET /api/diagnoses/{user_id} - Get user diagnoses"""
        print("\n=== Testing Get User Diagnoses ===")
        if not self.test_user_id:
            print("❌ No test user ID available")
            return False
            
        try:
            response = self.session.get(f"{self.base_url}/diagnoses/{self.test_user_id}")
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Number of diagnoses: {len(data)}")
                
                if len(data) > 0:
                    print(f"First diagnosis ID: {data[0].get('id')}")
                    print("✅ Get user diagnoses working correctly")
                    return True
                else:
                    print("✅ Get user diagnoses working (no diagnoses found)")
                    return True
            else:
                print(f"❌ Get user diagnoses failed with status {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Get user diagnoses error: {str(e)}")
            return False
    
    def test_get_all_diagnoses(self):
        """Test GET /api/diagnoses - Get all diagnoses"""
        print("\n=== Testing Get All Diagnoses ===")
        try:
            response = self.session.get(f"{self.base_url}/diagnoses")
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Total diagnoses: {len(data)}")
                print("✅ Get all diagnoses working correctly")
                return True
            else:
                print(f"❌ Get all diagnoses failed with status {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Get all diagnoses error: {str(e)}")
            return False
    
    def test_delete_diagnosis(self):
        """Test DELETE /api/diagnoses/{diagnosis_id} - Delete diagnosis"""
        print("\n=== Testing Delete Diagnosis ===")
        if not self.test_diagnosis_id:
            print("❌ No test diagnosis ID available")
            return False
            
        try:
            response = self.session.delete(f"{self.base_url}/diagnoses/{self.test_diagnosis_id}")
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {data}")
                print("✅ Delete diagnosis working correctly")
                return True
            else:
                print(f"❌ Delete diagnosis failed with status {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Delete diagnosis error: {str(e)}")
            return False
    
    def test_delete_nonexistent_diagnosis(self):
        """Test DELETE /api/diagnoses/{diagnosis_id} with invalid ID"""
        print("\n=== Testing Delete Non-existent Diagnosis ===")
        try:
            fake_id = str(uuid.uuid4())
            response = self.session.delete(f"{self.base_url}/diagnoses/{fake_id}")
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 404:
                print("✅ Non-existent diagnosis deletion handling working correctly")
                return True
            else:
                print(f"❌ Expected 404 for non-existent diagnosis, got {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Delete non-existent diagnosis error: {str(e)}")
            return False
    
    def test_large_image_handling(self):
        """Test diagnosis with large image file"""
        print("\n=== Testing Large Image Handling ===")
        try:
            # Create a large test image (2MB+)
            large_img = Image.new('RGB', (2000, 2000), color='green')
            buffer = io.BytesIO()
            large_img.save(buffer, format='JPEG', quality=95)
            img_data = buffer.getvalue()
            img_base64 = base64.b64encode(img_data).decode('utf-8')
            large_image = f"data:image/jpeg;base64,{img_base64}"
            
            print(f"Large image size: {len(img_data)} bytes")
            
            diagnosis_data = {
                "user_id": self.test_user_id,
                "plant_type": "بقوليات",
                "image_base64": large_image
            }
            
            response = self.session.post(
                f"{self.base_url}/diagnose",
                json=diagnosis_data,
                headers={"Content-Type": "application/json"},
                timeout=120  # Longer timeout for large image
            )
            
            print(f"Status Code: {response.status_code}")
            
            if response.status_code in [200, 413, 400]:  # Accept success or proper error handling
                print("✅ Large image handling working correctly")
                return True
            else:
                print(f"❌ Unexpected response for large image: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Large image test error: {str(e)}")
            return False
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("🌱 Starting Plant Disease Diagnosis API Backend Tests 🌱")
        print("=" * 60)
        
        test_results = {}
        
        # Basic API tests
        test_results['root_endpoint'] = self.test_root_endpoint()
        test_results['plant_info'] = self.test_plant_info_endpoint()
        
        # User management tests
        test_results['user_creation'] = self.test_user_creation()
        test_results['get_user'] = self.test_get_user()
        test_results['get_nonexistent_user'] = self.test_get_nonexistent_user()
        
        # AI diagnosis tests (core functionality)
        test_results['ai_diagnosis'] = self.test_plant_diagnosis_ai()
        test_results['invalid_image'] = self.test_invalid_image_diagnosis()
        test_results['large_image'] = self.test_large_image_handling()
        
        # Diagnosis retrieval tests
        test_results['get_user_diagnoses'] = self.test_get_user_diagnoses()
        test_results['get_all_diagnoses'] = self.test_get_all_diagnoses()
        
        # Diagnosis deletion tests
        test_results['delete_diagnosis'] = self.test_delete_diagnosis()
        test_results['delete_nonexistent_diagnosis'] = self.test_delete_nonexistent_diagnosis()
        
        # Summary
        print("\n" + "=" * 60)
        print("🔍 TEST RESULTS SUMMARY")
        print("=" * 60)
        
        passed = 0
        failed = 0
        
        for test_name, result in test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title()}: {status}")
            if result:
                passed += 1
            else:
                failed += 1
        
        print(f"\nTotal Tests: {len(test_results)}")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Success Rate: {(passed/len(test_results)*100):.1f}%")
        
        # Critical functionality check
        critical_tests = ['ai_diagnosis', 'user_creation', 'get_user']
        critical_passed = all(test_results.get(test, False) for test in critical_tests)
        
        if critical_passed:
            print("\n🎉 CRITICAL FUNCTIONALITY: All core features working!")
        else:
            print("\n⚠️  CRITICAL FUNCTIONALITY: Some core features failing!")
        
        return test_results

if __name__ == "__main__":
    tester = PlantDiagnosisAPITester()
    results = tester.run_all_tests()