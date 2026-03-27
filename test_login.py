#!/usr/bin/env python
"""Test login endpoint"""
import requests
import json
import time

# Wait for server to be ready
time.sleep(2)

try:
    # Test login with admin credentials
    url = 'http://localhost:5000/login'
    payload = {
        'username': 'admin',
        'password': 'admin1234'
    }
    
    print(f"Testing login endpoint: {url}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    response = requests.post(url, json=payload, timeout=5)
    
    print(f"\nResponse Status: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    print(f"Response Content Type: {response.headers.get('content-type')}")
    print(f"Response Body: {response.text[:500]}")
    
    # Try to parse JSON
    try:
        data = response.json()
        print(f"\n✅ Parsed JSON Response:")
        print(json.dumps(data, indent=2))
    except Exception as e:
        print(f"❌ Failed to parse JSON: {e}")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
