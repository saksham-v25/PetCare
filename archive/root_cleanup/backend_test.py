#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime
import time

class PetAdoptionAPITester:
    def __init__(self, base_url="https://smart-pet-care-5.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tokens = {}
        self.user_ids = {}
        self.pet_ids = []
        self.adoption_request_ids = []
        self.appointment_ids = []
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
            self.failed_tests.append(f"{name}: {details}")

    def make_request(self, method, endpoint, data=None, token=None, params=None):
        """Make HTTP request with proper headers"""
        url = f"{self.api_url}{endpoint}"
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = f'Bearer {token}'

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, params=params)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)
            
            return response
        except Exception as e:
            print(f"Request error: {str(e)}")
            return None

    def test_auth_registration(self):
        """Test user registration for all roles"""
        print("\n🔐 Testing Authentication & Registration...")
        
        # Test admin registration
        admin_data = {
            "name": "Test Admin",
            "email": "admin@petcare.com",
            "password": "admin123",
            "role": "admin"
        }
        
        response = self.make_request('POST', '/auth/register', admin_data)
        if response and response.status_code == 200:
            data = response.json()
            self.tokens['admin'] = data['token']
            self.user_ids['admin'] = data['user']['id']
            self.log_test("Admin Registration", True)
        else:
            self.log_test("Admin Registration", False, f"Status: {response.status_code if response else 'No response'}")

        # Test shelter registration
        shelter_data = {
            "name": "Happy Paws Shelter",
            "email": "shelter@example.com",
            "password": "shelter123",
            "role": "shelter",
            "shelter_name": "Happy Paws Shelter",
            "location": "New York"
        }
        
        response = self.make_request('POST', '/auth/register', shelter_data)
        if response and response.status_code == 200:
            data = response.json()
            self.tokens['shelter'] = data['token']
            self.user_ids['shelter'] = data['user']['id']
            self.log_test("Shelter Registration", True)
        else:
            self.log_test("Shelter Registration", False, f"Status: {response.status_code if response else 'No response'}")

        # Test vet registration
        vet_data = {
            "name": "Dr. Smith",
            "email": "vet@example.com",
            "password": "vet123",
            "role": "vet",
            "specialization": "General Practice",
            "location": "New York"
        }
        
        response = self.make_request('POST', '/auth/register', vet_data)
        if response and response.status_code == 200:
            data = response.json()
            self.tokens['vet'] = data['token']
            self.user_ids['vet'] = data['user']['id']
            self.log_test("Vet Registration", True)
        else:
            self.log_test("Vet Registration", False, f"Status: {response.status_code if response else 'No response'}")

        # Test adopter registration
        adopter_data = {
            "name": "John Doe",
            "email": "adopter@example.com",
            "password": "adopter123",
            "role": "adopter",
            "location": "New York"
        }
        
        response = self.make_request('POST', '/auth/register', adopter_data)
        if response and response.status_code == 200:
            data = response.json()
            self.tokens['adopter'] = data['token']
            self.user_ids['adopter'] = data['user']['id']
            self.log_test("Adopter Registration", True)
        else:
            self.log_test("Adopter Registration", False, f"Status: {response.status_code if response else 'No response'}")

    def test_auth_login(self):
        """Test login functionality"""
        print("\n🔑 Testing Login...")
        
        # Test admin login
        login_data = {"email": "admin@petcare.com", "password": "admin123"}
        response = self.make_request('POST', '/auth/login', login_data)
        if response and response.status_code == 200:
            self.log_test("Admin Login", True)
        else:
            self.log_test("Admin Login", False, f"Status: {response.status_code if response else 'No response'}")

        # Test invalid credentials
        invalid_data = {"email": "wrong@email.com", "password": "wrongpass"}
        response = self.make_request('POST', '/auth/login', invalid_data)
        if response and response.status_code == 401:
            self.log_test("Invalid Login Rejection", True)
        else:
            self.log_test("Invalid Login Rejection", False, "Should return 401")

    def test_admin_approval_workflow(self):
        """Test admin approval workflow"""
        print("\n👑 Testing Admin Approval Workflow...")
        
        if 'admin' not in self.tokens:
            self.log_test("Admin Approval Workflow", False, "No admin token available")
            return

        # Get pending users
        response = self.make_request('GET', '/admin/pending-users', token=self.tokens['admin'])
        if response and response.status_code == 200:
            pending_users = response.json()
            self.log_test("Get Pending Users", True)
            
            # Approve shelter and vet
            for user in pending_users:
                if user['role'] in ['shelter', 'vet']:
                    approve_response = self.make_request('POST', f'/admin/approve-user/{user["id"]}', token=self.tokens['admin'])
                    if approve_response and approve_response.status_code == 200:
                        self.log_test(f"Approve {user['role'].title()}", True)
                    else:
                        self.log_test(f"Approve {user['role'].title()}", False, f"Status: {approve_response.status_code if approve_response else 'No response'}")
        else:
            self.log_test("Get Pending Users", False, f"Status: {response.status_code if response else 'No response'}")

        # Test analytics
        response = self.make_request('GET', '/admin/analytics', token=self.tokens['admin'])
        if response and response.status_code == 200:
            analytics = response.json()
            self.log_test("Get Analytics", True)
            print(f"   📊 Analytics: {analytics}")
        else:
            self.log_test("Get Analytics", False, f"Status: {response.status_code if response else 'No response'}")

    def test_pet_management(self):
        """Test pet CRUD operations"""
        print("\n🐕 Testing Pet Management...")
        
        if 'shelter' not in self.tokens:
            self.log_test("Pet Management", False, "No shelter token available")
            return

        # Create a pet
        pet_data = {
            "name": "Buddy",
            "breed": "Golden Retriever",
            "age": 3,
            "gender": "Male",
            "health_status": "Healthy",
            "description": "Friendly and energetic dog"
        }
        
        response = self.make_request('POST', '/pets', pet_data, token=self.tokens['shelter'])
        if response and response.status_code == 200:
            pet = response.json()
            self.pet_ids.append(pet['id'])
            self.log_test("Create Pet", True)
        else:
            self.log_test("Create Pet", False, f"Status: {response.status_code if response else 'No response'}")

        # Get all pets
        response = self.make_request('GET', '/pets')
        if response and response.status_code == 200:
            pets = response.json()
            self.log_test("Get All Pets", True)
            print(f"   📋 Found {len(pets)} pets")
        else:
            self.log_test("Get All Pets", False, f"Status: {response.status_code if response else 'No response'}")

        # Get shelter's pets
        response = self.make_request('GET', '/shelter/pets', token=self.tokens['shelter'])
        if response and response.status_code == 200:
            shelter_pets = response.json()
            self.log_test("Get Shelter Pets", True)
        else:
            self.log_test("Get Shelter Pets", False, f"Status: {response.status_code if response else 'No response'}")

    def test_adoption_workflow(self):
        """Test adoption request workflow"""
        print("\n❤️ Testing Adoption Workflow...")
        
        if 'adopter' not in self.tokens or not self.pet_ids:
            self.log_test("Adoption Workflow", False, "Missing adopter token or pets")
            return

        # Create adoption request
        request_data = {
            "pet_id": self.pet_ids[0],
            "message": "I would love to adopt this pet!"
        }
        
        response = self.make_request('POST', '/adoption-requests', request_data, token=self.tokens['adopter'])
        if response and response.status_code == 200:
            adoption_request = response.json()
            self.adoption_request_ids.append(adoption_request['id'])
            self.log_test("Create Adoption Request", True)
        else:
            self.log_test("Create Adoption Request", False, f"Status: {response.status_code if response else 'No response'}")

        # Get adopter's requests
        response = self.make_request('GET', '/adoption-requests/my-requests', token=self.tokens['adopter'])
        if response and response.status_code == 200:
            my_requests = response.json()
            self.log_test("Get My Adoption Requests", True)
        else:
            self.log_test("Get My Adoption Requests", False, f"Status: {response.status_code if response else 'No response'}")

        # Get shelter's requests
        if 'shelter' in self.tokens:
            response = self.make_request('GET', '/shelter/adoption-requests', token=self.tokens['shelter'])
            if response and response.status_code == 200:
                shelter_requests = response.json()
                self.log_test("Get Shelter Adoption Requests", True)
                
                # Approve the request
                if self.adoption_request_ids:
                    response = self.make_request('PUT', f'/adoption-requests/{self.adoption_request_ids[0]}/status', 
                                               params={'new_status': 'approved'}, token=self.tokens['shelter'])
                    if response and response.status_code == 200:
                        self.log_test("Approve Adoption Request", True)
                    else:
                        self.log_test("Approve Adoption Request", False, f"Status: {response.status_code if response else 'No response'}")
            else:
                self.log_test("Get Shelter Adoption Requests", False, f"Status: {response.status_code if response else 'No response'}")

    def test_appointment_workflow(self):
        """Test appointment booking workflow"""
        print("\n📅 Testing Appointment Workflow...")
        
        if 'adopter' not in self.tokens or 'vet' not in self.user_ids:
            self.log_test("Appointment Workflow", False, "Missing adopter token or vet ID")
            return

        # Get available vets
        response = self.make_request('GET', '/vets')
        if response and response.status_code == 200:
            vets = response.json()
            self.log_test("Get Available Vets", True)
            print(f"   👨‍⚕️ Found {len(vets)} vets")
        else:
            self.log_test("Get Available Vets", False, f"Status: {response.status_code if response else 'No response'}")

        # Book appointment
        appointment_data = {
            "vet_id": self.user_ids['vet'],
            "pet_name": "Buddy",
            "date": "2024-12-25",
            "time": "10:00",
            "reason": "Regular checkup"
        }
        
        response = self.make_request('POST', '/appointments', appointment_data, token=self.tokens['adopter'])
        if response and response.status_code == 200:
            appointment = response.json()
            self.appointment_ids.append(appointment['id'])
            self.log_test("Book Appointment", True)
        else:
            self.log_test("Book Appointment", False, f"Status: {response.status_code if response else 'No response'}")

        # Get adopter's appointments
        response = self.make_request('GET', '/appointments/my-appointments', token=self.tokens['adopter'])
        if response and response.status_code == 200:
            my_appointments = response.json()
            self.log_test("Get My Appointments", True)
        else:
            self.log_test("Get My Appointments", False, f"Status: {response.status_code if response else 'No response'}")

        # Get vet's appointments
        if 'vet' in self.tokens:
            response = self.make_request('GET', '/vet/appointments', token=self.tokens['vet'])
            if response and response.status_code == 200:
                vet_appointments = response.json()
                self.log_test("Get Vet Appointments", True)
                
                # Confirm appointment
                if self.appointment_ids:
                    response = self.make_request('PUT', f'/appointments/{self.appointment_ids[0]}/status', 
                                               params={'new_status': 'confirmed'}, token=self.tokens['vet'])
                    if response and response.status_code == 200:
                        self.log_test("Confirm Appointment", True)
                    else:
                        self.log_test("Confirm Appointment", False, f"Status: {response.status_code if response else 'No response'}")
            else:
                self.log_test("Get Vet Appointments", False, f"Status: {response.status_code if response else 'No response'}")

    def test_medical_records(self):
        """Test medical records functionality"""
        print("\n🏥 Testing Medical Records...")
        
        if 'vet' not in self.tokens or not self.pet_ids:
            self.log_test("Medical Records", False, "Missing vet token or pet IDs")
            return

        # Create medical record
        record_data = {
            "pet_id": self.pet_ids[0],
            "diagnosis": "Healthy checkup",
            "prescription": "Vitamins",
            "vaccination_date": "2024-12-20",
            "notes": "Pet is in good health"
        }
        
        response = self.make_request('POST', '/medical-records', record_data, token=self.tokens['vet'])
        if response and response.status_code == 200:
            self.log_test("Create Medical Record", True)
        else:
            self.log_test("Create Medical Record", False, f"Status: {response.status_code if response else 'No response'}")

        # Get pet's medical records
        response = self.make_request('GET', f'/medical-records/pet/{self.pet_ids[0]}')
        if response and response.status_code == 200:
            records = response.json()
            self.log_test("Get Pet Medical Records", True)
            print(f"   📋 Found {len(records)} medical records")
        else:
            self.log_test("Get Pet Medical Records", False, f"Status: {response.status_code if response else 'No response'}")

    def test_ai_features(self):
        """Test AI-powered features"""
        print("\n🤖 Testing AI Features...")
        
        if 'adopter' not in self.tokens:
            self.log_test("AI Features", False, "Missing adopter token")
            return

        # Test AI pet recommendations
        recommendation_data = {
            "preferred_breed": "Golden Retriever",
            "preferred_age": "Young",
            "living_type": "House",
            "location": "New York"
        }
        
        response = self.make_request('POST', '/ai/recommend-pets', recommendation_data, token=self.tokens['adopter'])
        if response and response.status_code == 200:
            recommendations = response.json()
            self.log_test("AI Pet Recommendations", True)
            print(f"   🎯 AI Response: {recommendations.get('explanation', 'No explanation')[:100]}...")
        else:
            self.log_test("AI Pet Recommendations", False, f"Status: {response.status_code if response else 'No response'}")

        # Test disease prediction
        disease_data = {
            "symptoms": "Coughing and lethargy",
            "pet_age": 3,
            "breed": "Golden Retriever"
        }
        
        response = self.make_request('POST', '/ai/predict-disease', disease_data)
        if response and response.status_code == 200:
            prediction = response.json()
            self.log_test("AI Disease Prediction", True)
            print(f"   🩺 AI Prediction: {prediction.get('prediction', 'No prediction')[:100]}...")
        else:
            self.log_test("AI Disease Prediction", False, f"Status: {response.status_code if response else 'No response'}")

    def test_role_based_access(self):
        """Test role-based access control"""
        print("\n🔒 Testing Role-Based Access Control...")
        
        # Test unauthorized access to admin endpoints
        if 'adopter' in self.tokens:
            response = self.make_request('GET', '/admin/analytics', token=self.tokens['adopter'])
            if response and response.status_code == 403:
                self.log_test("Block Non-Admin from Analytics", True)
            else:
                self.log_test("Block Non-Admin from Analytics", False, "Should return 403")

        # Test unauthorized pet creation
        if 'adopter' in self.tokens:
            pet_data = {"name": "Test", "breed": "Test", "age": 1, "gender": "Male", "health_status": "Healthy"}
            response = self.make_request('POST', '/pets', pet_data, token=self.tokens['adopter'])
            if response and response.status_code == 403:
                self.log_test("Block Non-Shelter from Pet Creation", True)
            else:
                self.log_test("Block Non-Shelter from Pet Creation", False, "Should return 403")

    def run_all_tests(self):
        """Run all test suites"""
        print("🚀 Starting Pet Adoption System API Tests...")
        print(f"🌐 Testing against: {self.base_url}")
        
        start_time = time.time()
        
        # Run test suites
        self.test_auth_registration()
        self.test_auth_login()
        self.test_admin_approval_workflow()
        self.test_pet_management()
        self.test_adoption_workflow()
        self.test_appointment_workflow()
        self.test_medical_records()
        self.test_ai_features()
        self.test_role_based_access()
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Print summary
        print(f"\n📊 Test Summary:")
        print(f"   ⏱️  Duration: {duration:.2f} seconds")
        print(f"   ✅ Passed: {self.tests_passed}/{self.tests_run}")
        print(f"   ❌ Failed: {len(self.failed_tests)}")
        
        if self.failed_tests:
            print(f"\n❌ Failed Tests:")
            for failure in self.failed_tests:
                print(f"   - {failure}")
        
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"\n🎯 Success Rate: {success_rate:.1f}%")
        
        return success_rate >= 80  # Consider 80%+ as passing

if __name__ == "__main__":
    tester = PetAdoptionAPITester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)