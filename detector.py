#!/usr/bin/env python3
"""
detector.py — GPU FP16 inference for Jetson Nano
FP16 uses half the memory of FP32 and is 3-5x faster on GPU.
Target: 3-5 fps on Jetson Nano → enough to reliably catch normal walking speed.
"""
import sys
import cv2
import numpy as np
import torch


class PersonDetector:
    """YOLOv5n with GPU FP16 inference — fast enough for real-time people counting."""

    def __init__(self, yolov5_dir, model_name, confidence=0.35, device=None):
        if yolov5_dir not in sys.path:
            sys.path.insert(0, yolov5_dir)

        # Use GPU (CUDA:0) for 3-5x speed boost over CPU
        if torch.cuda.is_available():
            self.device = '0'
            self.use_fp16 = True
            print("[Detector] Using GPU with FP16 — targeting 3-5fps")
        else:
            self.device = 'cpu'
            self.use_fp16 = False
            print("[Detector] GPU not available, falling back to CPU")

        print(f"[Detector] Loading {model_name} ...")

        with torch.no_grad():
            self.model = torch.hub.load(
                yolov5_dir, 'custom',
                path=model_name,
                source='local',
                device=self.device,
                force_reload=False
            )

        # Convert to FP16 to cut memory usage in half
        if self.use_fp16:
            self.model.half()

        self.model.conf    = confidence
        self.model.iou     = 0.45
        self.model.classes = [0]    # person only
        self.model.max_det = 15     # max detections per frame
        self.model.eval()

        # Inference resolution — 256 for speed, 320 for accuracy
        self.imgsz = 320

        print(f"[Detector] Model ready (FP16={self.use_fp16}, imgsz={self.imgsz})")

    def warmup(self):
        """Warm up model — eliminates first-inference latency."""
        dummy = torch.zeros(1, 3, self.imgsz, self.imgsz)
        if self.use_fp16:
            dummy = dummy.half()
        if self.device != 'cpu':
            dummy = dummy.cuda()
        with torch.no_grad():
            self.model(dummy)
        # Clear cache after warmup
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        print("[Detector] Warmup done!")

    def detect(self, frame):
        """
        Detect persons in BGR frame.
        Returns list of (x1, y1, x2, y2, confidence).
        """
        h, w = frame.shape[:2]

        # Resize to inference size
        small = cv2.resize(frame, (self.imgsz, self.imgsz))

        with torch.no_grad():
            results = self.model(small)

        # Free GPU cache after each inference to prevent buildup
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        detections = []
        if results is not None and len(results.xyxy) > 0:
            preds = results.xyxy[0].cpu().numpy()
            for pred in preds:
                x1, y1, x2, y2, conf, cls = pred
                if int(cls) != 0:
                    continue
                # Scale back to original frame dimensions
                x1 = int(x1 * w / self.imgsz)
                y1 = int(y1 * h / self.imgsz)
                x2 = int(x2 * w / self.imgsz)
                y2 = int(y2 * h / self.imgsz)
                detections.append((x1, y1, x2, y2, float(conf)))

        return detections
