#!/usr/bin/env python
"""Analyze detection to find false positives and true negatives"""
import os
from pathlib import Path
from detection import get_detector
import random

detector = get_detector()
uploads_dir = Path('uploads')

# Get all PNG and JPG files
image_files = list(uploads_dir.glob('*.png')) + list(uploads_dir.glob('*.jpg')) + list(uploads_dir.glob('*.jpeg'))
image_files = [f for f in image_files if not f.name.startswith('webcam')]

# Get 30 random images
if len(image_files) > 30:
    test_images = random.sample(image_files, 30)
else:
    test_images = image_files

print(f"📊 Detailed Analysis of {len(test_images)} Images:\n")
print("="*80)

helmet_positive = []
helmet_negative = []
errors = []

for img_path in sorted(test_images):
    try:
        result = detector.detect_from_image(str(img_path))
        is_helmet = result.get('helmet_detected', False)
        confidence = result.get('confidence', 0)
        
        status = "🟢 HELMET" if is_helmet else "🔴 NO"
        filename = img_path.name[:60]
        
        if is_helmet:
            helmet_positive.append((img_path.name, confidence))
            marker = "✅"
        else:
            helmet_negative.append((img_path.name, confidence))
            marker = "❌"
        
        print(f"{status}  {marker}  {filename:<60}  conf={confidence:.2f}")
            
    except Exception as e:
        errors.append((img_path.name, str(e)))
        print(f"ERROR  {img_path.name[:60]:<60}  {str(e)[:30]}")

print("\n" + "="*80)
print(f"\n📈 Summary:")
print(f"  🟢 Helmets detected:     {len(helmet_positive)}")
print(f"  🔴 No helmets detected:   {len(helmet_negative)}")
print(f"  ❌ Errors:                {len(errors)}")

if helmet_positive:
    avg_helmet_conf = sum(c for _, c in helmet_positive) / len(helmet_positive)
    print(f"  \n  Average helmet confidence: {avg_helmet_conf:.2f}")
    
if helmet_negative:
    avg_no_helmet_conf = sum(c for _, c in helmet_negative) / len(helmet_negative)
    print(f"  Average no-helmet confidence: {avg_no_helmet_conf:.2f}")
