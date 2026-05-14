import requests
import sys
from datetime import datetime
import json

class TireInventoryAPITester:
    def __init__(self, base_url="https://inventory-bot-tg.preview.emergentagent.com"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        if headers is None:
            headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json() if response.content else {}
                    if response_data:
                        print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                except:
                    print(f"   Response: {response.text[:100]}...")
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")
                self.failed_tests.append({
                    "test": name,
                    "endpoint": endpoint,
                    "expected": expected_status,
                    "actual": response.status_code,
                    "response": response.text[:200]
                })

            return success, response.json() if success and response.content else {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.failed_tests.append({
                "test": name,
                "endpoint": endpoint,
                "error": str(e)
            })
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test(
            "Root API Endpoint",
            "GET",
            "api/",
            200
        )

    def test_stats_endpoint(self):
        """Test dashboard stats endpoint"""
        return self.run_test(
            "Dashboard Stats",
            "GET", 
            "api/stats",
            200
        )

    def test_inventory_endpoint(self):
        """Test inventory listing endpoint"""
        return self.run_test(
            "Inventory List",
            "GET",
            "api/inventory",
            200
        )

    def test_inventory_count(self):
        """Test inventory count endpoint"""
        return self.run_test(
            "Inventory Count",
            "GET",
            "api/inventory/count",
            200
        )

    def test_brands_endpoint(self):
        """Test brands endpoint"""
        return self.run_test(
            "Brands List",
            "GET",
            "api/brands",
            200
        )

    def test_export_excel(self):
        """Test Excel export endpoint"""
        success, _ = self.run_test(
            "Excel Export",
            "GET",
            "api/export/excel",
            200
        )
        return success

    def test_export_csv(self):
        """Test CSV export endpoint"""
        success, _ = self.run_test(
            "CSV Export", 
            "GET",
            "api/export/csv",
            200
        )
        return success

    def test_inventory_with_filters(self):
        """Test inventory with search and filter parameters"""
        test_cases = [
            ("Search Filter", "api/inventory?search=test", 200),
            ("Brand Filter", "api/inventory?brand=TestBrand", 200),
            ("Season Filter", "api/inventory?season=Yazlık", 200),
            ("Status Filter", "api/inventory?status=in_stock", 200),
            ("Pagination", "api/inventory?skip=0&limit=5", 200),
        ]
        
        all_passed = True
        for name, endpoint, expected_status in test_cases:
            success, _ = self.run_test(name, "GET", endpoint, expected_status)
            if not success:
                all_passed = False
        
        return all_passed

    def test_nonexistent_item(self):
        """Test getting non-existent inventory item"""
        return self.run_test(
            "Non-existent Item",
            "GET",
            "api/inventory/nonexistent-id",
            404
        )

def main():
    print("🚀 Starting Tire Inventory API Tests")
    print("=" * 50)
    
    # Setup
    tester = TireInventoryAPITester()
    
    # Run all tests
    print("\n📋 Testing Core API Endpoints...")
    tester.test_root_endpoint()
    tester.test_stats_endpoint()
    tester.test_inventory_endpoint()
    tester.test_inventory_count()
    tester.test_brands_endpoint()
    
    print("\n📊 Testing Export Functionality...")
    tester.test_export_excel()
    tester.test_export_csv()
    
    print("\n🔍 Testing Search and Filters...")
    tester.test_inventory_with_filters()
    
    print("\n🚫 Testing Error Handling...")
    tester.test_nonexistent_item()
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Final Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.failed_tests:
        print(f"\n❌ Failed Tests ({len(tester.failed_tests)}):")
        for failure in tester.failed_tests:
            error_msg = failure.get('error', f"Expected {failure.get('expected')}, got {failure.get('actual')}")
            print(f"   • {failure['test']}: {error_msg}")
    
    success_rate = (tester.tests_passed / tester.tests_run) * 100 if tester.tests_run > 0 else 0
    print(f"\n🎯 Success Rate: {success_rate:.1f}%")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())