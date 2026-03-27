#!/usr/bin/env python
"""Find balance between true positives and false positives"""
import os
from pathlib import Path
from detection import get_detector

detector = get_detector()

# Manually identify which files should be helmet vs no-helmet based on content
test_cases = [
    # Format: (filename, should_be_helmet)
    ('20260327_080029_helmet_1.png', True),      # Motorcycle riders with helmets
    ('20260327_080042_helmet_pic.png', True),    # Clear helmet photo
    ('20260325_150057_helmet_pic.png', True),    # Clear helmet
    ('20260325_165924_phone_cell.png', False),   # Business people on phones
    ('20260326_051914_456.png', False),          # Person on bike without helmet
    ('20260326_062921_234.png', False),          # Woman and child sitting (no helmet)
]

print("📊 Balanced Test on Known Images:\n")
print("="*80)

correct = 0
incorrect = 0

for filename, should_be_helmet in test_cases:
    filepath = Path('uploads') / filename
    
    if not filepath.exists():
        print(f"⚠️  NOT FOUND: {filename}")
        continue
    
    try:
        result = detector.detect_from_image(str(filepath))
        detected = result.get('helmet_detected', False)
        confidence = result.get('confidence', 0)
        
        is_correct = (detected == should_be_helmet)
        status = "✅" if is_correct else "❌"
        expected = "HELMET" if should_be_helmet else "NO HELMET"
        detected_str = "HELMET" if detected else "NO HELMET"
        
        marker = "✓" if is_correct else "✗"
        print(f"{marker} {status}  {filename[:50]:<50}")
        print(f"     Expected: {expected}, Got: {detected_str} (conf={confidence:.2f})")
        
        if is_correct:
            correct += 1
        else:
            incorrect += 1
            
    except Exception as e:
        print(f"❌ ERROR  {filename[:50]:<50} {str(e)[:40]}")

print("\n" + "="*80)
print(f"\n📈 Results:")
print(f"  ✅ Correct: {correct}")
print(f"  ❌ Incorrect: {incorrect}")
print(f"  Accuracy: {correct}/{correct+incorrect} = {100*correct/(correct+incorrect):.1f}%")
