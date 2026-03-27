#!/usr/bin/env python3
"""
Helmet Detection Video Streaming Demo
Demonstrates the new real-time video streaming with helmet detection.
"""

import cv2
import time
from detection import get_detector

def demo_streaming():
    """Demo the video streaming functionality"""
    print("🎥 Helmet Detection Video Streaming Demo")
    print("=" * 50)

    # Initialize detector
    detector = get_detector()
    print("✅ Detector initialized")

    # Open webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Could not open webcam")
        return

    print("✅ Webcam opened successfully")
    print("📺 Streaming with real-time helmet detection...")
    print("Press 'q' to quit the demo")

    frame_count = 0
    start_time = time.time()

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("❌ Failed to read frame")
                break

            frame_count += 1

            # Process frame
            result = detector.detect_from_cv2_frame(frame)

            # Get annotated frame
            annotated_frame = result.get('frame', frame)
            if annotated_frame is None:
                annotated_frame = frame

            # Add info overlay
            fps = frame_count / (time.time() - start_time)
            cv2.putText(annotated_frame, f"FPS: {fps:.1f}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(annotated_frame, f"Frame: {frame_count}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            # Display result
            helmet_status = "HELMET DETECTED" if result.get('helmet_detected', False) else "NO HELMET"
            color = (0, 255, 0) if result.get('helmet_detected', False) else (0, 0, 255)
            cv2.putText(annotated_frame, helmet_status, (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

            # Show frame
            cv2.imshow('Helmet Detection Stream', annotated_frame)

            # Check for quit
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except KeyboardInterrupt:
        print("\n🛑 Demo interrupted by user")
    except Exception as e:
        print(f"❌ Demo error: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()

    print("\n📊 Demo Summary:")
    print(f"   • Total frames processed: {frame_count}")
    if frame_count > 0:
        duration = time.time() - start_time
        avg_fps = frame_count / duration
        print(f"   • Average FPS: {avg_fps:.1f}")
    print("✅ Demo completed successfully!")

if __name__ == "__main__":
    demo_streaming()