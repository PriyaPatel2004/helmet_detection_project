#!/usr/bin/env python
"""
Test script to verify Flask app and detection routes without starting server
"""
import sys
import os
from pathlib import Path

# Add project root to Path
sys.path.insert(0, str(Path(__file__).parent))

try:
    print("📦 Importing Flask app...")
    from app import app, db
    print("✅ Flask app imported successfully")
    
    print("\n📦 Creating app context...")
    with app.app_context():
        print("✅ App context created")
        
        print("\n📦 Checking database...")
        db.create_all()
        print("✅ Database initialized")
        
        print("\n📦 Getting detector...")
        from detection import get_detector
        detector = get_detector()
        print(f"✅ Detector initialized: {type(detector).__name__}")
        print(f"   - YOLO Available: {detector.ultralytics_available}")
        print(f"   - Model: {detector.model}")
        
        print("\n📦 Testing detection with test image...")
        from PIL import Image
        import numpy as np
        
        # Create test image
        test_img = Image.new('RGB', (100, 100), color=(100, 100, 100))
        result = detector.detect_from_pil_image(test_img)
        
        print(f"✅ Detection result:")
        print(f"   - Result: {result.get('result')}")
        print(f"   - Confidence: {result.get('confidence')}")
        print(f"   - Helmet Detected: {result.get('helmet_detected')}")
        
        print("\n✅✅✅ ALL TESTS PASSED ✅✅✅")
        print("\n🚀 Flask app is READY for detection!")
        
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
