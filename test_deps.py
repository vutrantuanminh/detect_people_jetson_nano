#!/usr/bin/env python3
# test_deps.py - Check YOLOv5 dependencies and model loading
import sys
sys.path.insert(0, "yolov5")

print("=== Dependency Check ===")
deps = {}
for name in ['yaml', 'pandas', 'seaborn', 'tqdm', 'torchvision', 'PIL', 'cv2', 'scipy', 'torch']:
    try:
        __import__(name)
        deps[name] = "OK"
    except ImportError:
        deps[name] = "MISSING"

for k, v in deps.items():
    print("  {}: {}".format(k, v))

missing = [k for k,v in deps.items() if v == "MISSING"]
if missing:
    print("\nMISSING PACKAGES: {}".format(", ".join(missing)))
    print("Install with: pip3 install {}".format(" ".join(missing)))
    sys.exit(1)

print("\n=== YOLOv5 Model Load Test ===")
import torch
print("Loading YOLOv5n from local .pt file...")
device = '0' if torch.cuda.is_available() else 'cpu'
print('Using device:', device)
model = torch.hub.load('./yolov5', 'custom', path='yolov5n.pt', source='local', device=device)
model.conf = 0.5
model.classes = [0]
print("Model loaded!")

import numpy as np
print("Running inference on blank frame...")
frame = np.zeros((480, 640, 3), dtype=np.uint8)
results = model(frame)
print("Detections: {}".format(len(results.xyxy[0])))
print("\n=== ALL TESTS PASSED ===")
