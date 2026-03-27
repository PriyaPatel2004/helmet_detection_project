#!/usr/bin/env python
import sys
print(f"Python: {sys.executable}")
print(f"Version: {sys.version}")

try:
    import torch
    print(f"PyTorch: {torch.__version__}")
    print(f"PyTorch file: {torch.__file__}")
except Exception as e:
    print(f"PyTorch error: {e}")
    print(f"Error type: {type(e).__name__}")
    import traceback
    traceback.print_exc()

try:
    from ultralytics import YOLO
    print("Ultralytics: Available")
except Exception as e:
    print(f"Ultralytics error: {e}")
