#!/usr/bin/env python3
"""Test video detection functionality"""

import os
import cv2
import subprocess
from pathlib import Path

# Create a test video file with frames
def create_test_video():
    """Create a simple test video"""
    output_path = "test_video.mp4"
    
    # Create video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, 10.0, (640, 480))
    
    # Create 30 frames (3 seconds at 10 FPS)
    for i in range(30):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        if i < 10:
            # First 1 second: blank frame
            cv2.putText(frame, "Test Video - Frame 1-10", (50, 240), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        elif i < 20:
            # Second 1 second: some content
            cv2.putText(frame, "Test Video - Frame 11-20", (50, 240), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        else:
            # Third 1 second: different content
            cv2.putText(frame, "Test Video - Frame 21-30", (50, 240), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        
        out.write(frame)
    
    out.release()
    return output_path

import numpy as np

# Create test video
video_path = create_test_video()
print(f"✅ Created test video: {video_path}")

# Test detection
from detection import get_detector

detector = get_detector()
result = detector.detect_from_video(video_path)

print(f"\n📊 Detection Results:")
print(f"  Total helmets: {result.get('total_helmets')}")
print(f"  Total no helmets: {result.get('total_no_helmets')}")
print(f"  Total people: {result.get('total_people')}")
print(f"  Frames processed: {result.get('frames_processed')}")
print(f"  Total video frames: {result.get('total_video_frames')}")
print(f"  Helmet %: {result.get('helmet_percentage')}%")
print(f"  Message: {result.get('message')}")

# Cleanup
if os.path.exists(video_path):
    os.remove(video_path)
    print(f"\n✅ Test video cleaned up")
