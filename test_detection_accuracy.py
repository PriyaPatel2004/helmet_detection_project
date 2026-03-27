#!/usr/bin/env python
"""Test detection accuracy on uploaded images"""
import os
from pathlib import Path
from detection import get_detector
from PIL import Image

detector = get_detector()
uploads_dir = Path('uploads')

# Sample some helmet images to test
test_images = [
    'uploads/20260327_080029_helmet_1.png',
    'uploads/20260327_080042_helmet_pic.png',
    'uploads/20260325_150057_helmet_pic.png',
    'uploads/20260325_165924_phone_cell.png',
    'uploads/webcam_20260327_074537.jpg',
]

print("🔍 Testing detection accuracy on real images:\n")

for img_path in test_images:
    if not Path(img_path).exists():
        continue
    
    print(f"📷 {Path(img_path).name}")
    try:
        result = detector.detect_from_image(img_path)
        print(f"   Result: {result.get('result')}")
        print(f"   Confidence: {result.get('confidence'):.3f}")
        print(f"   Helmet Detected: {result.get('helmet_detected')}")
        print()
    except Exception as e:
        print(f"   ❌ Error: {e}\n")
