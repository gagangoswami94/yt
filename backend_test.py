#!/usr/bin/env python3

import requests
import json
import sys
import time
from datetime import datetime

class CreatorPalAPITester:
    def __init__(self, base_url="https://creatorpal-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_base = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.project_id = None
        self.script_id = None
        self.blueprint_id = None
        self.video_id = None

    def log_test(self, name, success, details="", response_data=None):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details,
            "response_data": response_data
        })

    def run_test(self, name, method, endpoint, expected_status=200, data=None, timeout=30):
        """Run a single API test"""
        url = f"{self.api_base}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=timeout)

            print(f"   Status: {response.status_code}")
            
            success = response.status_code == expected_status
            response_data = None
            
            if response.headers.get('content-type', '').startswith('application/json'):
                try:
                    response_data = response.json()
                    if success and response_data:
                        print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                except:
                    pass
            
            if success:
                self.log_test(name, True, response_data=response_data)
                return True, response_data
            else:
                error_msg = f"Expected {expected_status}, got {response.status_code}"
                if response_data:
                    error_msg += f" - {response_data}"
                self.log_test(name, False, error_msg)
                return False, response_data

        except Exception as e:
            error_msg = f"Request failed: {str(e)}"
            self.log_test(name, False, error_msg)
            print(f"   Error: {error_msg}")
            return False, {}

    def test_health_endpoints(self):
        """Test health and basic endpoints"""
        print("\n" + "="*50)
        print("TESTING HEALTH & BASIC ENDPOINTS")
        print("="*50)
        
        # Test root endpoint
        self.run_test("Root Endpoint", "GET", "", 200)
        
        # Test health endpoint
        self.run_test("Health Check", "GET", "health", 200)
        
        # Test templates endpoint
        success, templates = self.run_test("Get Templates", "GET", "templates", 200)
        if success and templates:
            print(f"   Found {len(templates.get('video_formats', []))} video formats")
            print(f"   Found {len(templates.get('content_categories', []))} content categories")

    def test_avatars_and_voices(self):
        """Test avatars and voices endpoints"""
        print("\n" + "="*50)
        print("TESTING AVATARS & VOICES")
        print("="*50)
        
        # Test avatars
        success, avatars = self.run_test("Get Avatars", "GET", "avatars", 200)
        if success and avatars:
            print(f"   Found {len(avatars)} avatars")
            for avatar in avatars[:2]:  # Show first 2
                print(f"   - {avatar.get('name', 'Unknown')} ({avatar.get('style', 'default')})")
        
        # Test voices
        success, voices = self.run_test("Get Voices", "GET", "voices", 200)
        if success and voices:
            print(f"   Found {len(voices)} voices")
            for voice in voices[:2]:  # Show first 2
                print(f"   - {voice.get('name', 'Unknown')} ({voice.get('language', 'en')})")

    def test_project_workflow(self):
        """Test complete project workflow"""
        print("\n" + "="*50)
        print("TESTING PROJECT WORKFLOW")
        print("="*50)
        
        # Create project
        project_data = {
            "title": "Test AI Video Project",
            "video_format": "standard",
            "content_category": "education",
            "tone_style": "professional",
            "target_audience": "tech enthusiasts",
            "language": "en",
            "topic": "How AI is revolutionizing content creation with tools like ChatGPT and Claude",
            "description": "A comprehensive guide covering the latest AI tools for creators"
        }
        
        success, project = self.run_test("Create Project", "POST", "projects", 201, project_data)
        if success and project:
            self.project_id = project.get('id')
            print(f"   Created project: {self.project_id}")
        
        # Get projects list
        success, projects = self.run_test("Get Projects List", "GET", "projects", 200)
        if success and projects:
            print(f"   Found {len(projects)} total projects")
        
        # Get specific project
        if self.project_id:
            success, project_detail = self.run_test("Get Project Details", "GET", f"projects/{self.project_id}", 200)

    def test_script_generation(self):
        """Test script generation workflow"""
        print("\n" + "="*50)
        print("TESTING SCRIPT GENERATION")
        print("="*50)
        
        if not self.project_id:
            print("❌ No project ID available, skipping script tests")
            return
        
        # Generate script
        script_data = {"project_id": self.project_id}
        success, script = self.run_test("Generate Script", "POST", "scripts/generate", 200, script_data, timeout=60)
        if success and script:
            self.script_id = script.get('id')
            print(f"   Generated script: {self.script_id}")
            print(f"   Script has {len(script.get('components', []))} components")
            print(f"   Generated {len(script.get('hooks', []))} hooks")
            print(f"   Estimated runtime: {script.get('estimated_runtime', 'N/A')}")
        
        # Get script by project
        if self.script_id:
            success, script_detail = self.run_test("Get Script by Project", "GET", f"scripts/project/{self.project_id}", 200)
        
        # Test hooks generation
        hooks_data = {
            "topic": "AI content creation tools",
            "tone": "energetic",
            "category": "education",
            "count": 5
        }
        success, hooks = self.run_test("Generate Hooks Only", "POST", "scripts/hooks", 200, hooks_data)
        if success and hooks:
            print(f"   Generated {len(hooks.get('hooks', []))} standalone hooks")

    def test_delivery_guidance(self):
        """Test delivery guidance generation"""
        print("\n" + "="*50)
        print("TESTING DELIVERY GUIDANCE")
        print("="*50)
        
        if not self.script_id:
            print("❌ No script ID available, skipping delivery tests")
            return
        
        delivery_data = {"script_id": self.script_id}
        success, delivery = self.run_test("Generate Delivery Guidance", "POST", "delivery/generate", 200, delivery_data, timeout=45)
        if success and delivery:
            guidance = delivery.get('delivery_guidance', [])
            print(f"   Generated guidance for {len(guidance)} lines")

    def test_editing_blueprint(self):
        """Test editing blueprint generation"""
        print("\n" + "="*50)
        print("TESTING EDITING BLUEPRINT")
        print("="*50)
        
        if not self.script_id:
            print("❌ No script ID available, skipping blueprint tests")
            return
        
        blueprint_data = {
            "script_id": self.script_id,
            "style_preset": "mr_beast"
        }
        success, blueprint = self.run_test("Generate Editing Blueprint", "POST", "editing-blueprint/generate", 200, blueprint_data, timeout=45)
        if success and blueprint:
            self.blueprint_id = blueprint.get('id')
            print(f"   Generated blueprint: {self.blueprint_id}")
            print(f"   Visual instructions: {len(blueprint.get('visual_instructions', []))}")
            print(f"   Audio instructions: {len(blueprint.get('audio_instructions', []))}")
            print(f"   Engagement elements: {len(blueprint.get('engagement_elements', []))}")
        
        # Get blueprint by project
        if self.blueprint_id:
            success, blueprint_detail = self.run_test("Get Blueprint by Project", "GET", f"editing-blueprint/project/{self.project_id}", 200)

    def test_video_generation(self):
        """Test video generation (demo mode)"""
        print("\n" + "="*50)
        print("TESTING VIDEO GENERATION (DEMO MODE)")
        print("="*50)
        
        if not self.script_id:
            print("❌ No script ID available, skipping video tests")
            return
        
        video_data = {
            "project_id": self.project_id,
            "script_id": self.script_id,
            "avatar_id": "avatar_demo_1",
            "voice_id": "voice_demo_1",
            "background_type": "color",
            "background_value": "#1a1a1a",
            "aspect_ratio": "16:9"
        }
        success, video = self.run_test("Generate Avatar Video", "POST", "videos/generate", 200, video_data)
        if success and video:
            self.video_id = video.get('id')
            print(f"   Started video generation: {self.video_id}")
            print(f"   Status: {video.get('status', 'unknown')}")
        
        # Check video status
        if self.video_id:
            time.sleep(2)  # Wait a bit for processing
            success, video_status = self.run_test("Get Video Status", "GET", f"videos/{self.video_id}", 200)
            if success and video_status:
                print(f"   Video status: {video_status.get('status', 'unknown')}")

    def test_translation(self):
        """Test translation functionality"""
        print("\n" + "="*50)
        print("TESTING TRANSLATION")
        print("="*50)
        
        translate_data = {
            "text": "Hello, welcome to our AI content creation tutorial!",
            "target_language": "Spanish"
        }
        success, translation = self.run_test("Translate Text", "POST", "translate", 200, translate_data, timeout=30)
        if success and translation:
            print(f"   Original: {translation.get('original', '')}")
            print(f"   Translated: {translation.get('translated', '')}")

    def cleanup_test_data(self):
        """Clean up test project"""
        print("\n" + "="*50)
        print("CLEANUP")
        print("="*50)
        
        if self.project_id:
            success, _ = self.run_test("Delete Test Project", "DELETE", f"projects/{self.project_id}", 200)

    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting CreatorPal API Tests")
        print(f"Testing against: {self.base_url}")
        
        start_time = time.time()
        
        try:
            self.test_health_endpoints()
            self.test_avatars_and_voices()
            self.test_project_workflow()
            self.test_script_generation()
            self.test_delivery_guidance()
            self.test_editing_blueprint()
            self.test_video_generation()
            self.test_translation()
            self.cleanup_test_data()
        except KeyboardInterrupt:
            print("\n⚠️ Tests interrupted by user")
        except Exception as e:
            print(f"\n💥 Unexpected error: {e}")
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Print summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"Tests run: {self.tests_run}")
        print(f"Tests passed: {self.tests_passed}")
        print(f"Tests failed: {self.tests_run - self.tests_passed}")
        print(f"Success rate: {(self.tests_passed/self.tests_run*100):.1f}%" if self.tests_run > 0 else "0%")
        print(f"Duration: {duration:.1f} seconds")
        
        # Show failed tests
        failed_tests = [t for t in self.test_results if not t['success']]
        if failed_tests:
            print(f"\n❌ FAILED TESTS ({len(failed_tests)}):")
            for test in failed_tests:
                print(f"   - {test['test']}: {test['details']}")
        
        return self.tests_passed == self.tests_run

def main():
    tester = CreatorPalAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())