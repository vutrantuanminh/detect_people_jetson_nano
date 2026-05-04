# tracker.py — Centroid-Based Object Tracker
from collections import OrderedDict
import numpy as np
from scipy.spatial import distance as dist


class CentroidTracker:
    """
    Simple centroid-based multi-object tracker.

    Algorithm:
    1. Compute centroid of each detection bounding box
    2. Match new centroids to existing tracked objects using Euclidean distance
    3. Assign persistent IDs to tracked objects
    4. Deregister objects that haven't been seen for MAX_DISAPPEARED frames
    """

    def __init__(self, max_disappeared=30, max_distance=80):
        """
        Args:
            max_disappeared: Number of consecutive frames an object can be
                             missing before it's deregistered
            max_distance: Maximum distance (pixels) between centroids to
                          consider them the same object
        """
        self.next_object_id = 0
        self.objects = OrderedDict()       # {object_id: centroid (cx, cy)}
        self.bboxes = OrderedDict()        # {object_id: (x1, y1, x2, y2)}
        self.disappeared = OrderedDict()   # {object_id: frames_disappeared}
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance

    def register(self, centroid, bbox):
        """Register a new object with the next available ID."""
        self.objects[self.next_object_id] = centroid
        self.bboxes[self.next_object_id] = bbox
        self.disappeared[self.next_object_id] = 0
        self.next_object_id += 1

    def deregister(self, object_id):
        """Deregister an object ID."""
        del self.objects[object_id]
        del self.bboxes[object_id]
        del self.disappeared[object_id]

    def update(self, detections):
        """
        Update tracker with new detections.

        Args:
            detections: List of [x1, y1, x2, y2, confidence]

        Returns:
            OrderedDict {object_id: centroid (cx, cy)}
        """
        # If no detections, mark all existing objects as disappeared
        if len(detections) == 0:
            for object_id in list(self.disappeared.keys()):
                self.disappeared[object_id] += 1
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id)
            return self.objects

        # Compute centroids from detections
        input_centroids = []
        input_bboxes = []
        for det in detections:
            x1, y1, x2, y2 = det[0], det[1], det[2], det[3]
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2
            input_centroids.append((cx, cy))
            input_bboxes.append((x1, y1, x2, y2))

        input_centroids = np.array(input_centroids)

        # If no existing objects, register all new detections
        if len(self.objects) == 0:
            for i in range(len(input_centroids)):
                self.register(input_centroids[i], input_bboxes[i])
        else:
            # Match existing objects to new detections
            object_ids = list(self.objects.keys())
            object_centroids = np.array(list(self.objects.values()))

            # Compute distance matrix between existing and new centroids
            D = dist.cdist(object_centroids, input_centroids)

            # Sort by distance: find the smallest value in each row,
            # then sort the row indices based on their minimum values
            rows = D.min(axis=1).argsort()
            cols = D.argmin(axis=1)[rows]

            used_rows = set()
            used_cols = set()

            for (row, col) in zip(rows, cols):
                if row in used_rows or col in used_cols:
                    continue

                # If distance is too large, skip (not the same object)
                if D[row, col] > self.max_distance:
                    continue

                # Update the object with new centroid
                object_id = object_ids[row]
                self.objects[object_id] = input_centroids[col]
                self.bboxes[object_id] = input_bboxes[col]
                self.disappeared[object_id] = 0

                used_rows.add(row)
                used_cols.add(col)

            # Handle unmatched existing objects (disappeared)
            unused_rows = set(range(D.shape[0])) - used_rows
            for row in unused_rows:
                object_id = object_ids[row]
                self.disappeared[object_id] += 1
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id)

            # Handle unmatched new detections (register new objects)
            unused_cols = set(range(D.shape[1])) - used_cols
            for col in unused_cols:
                self.register(input_centroids[col], input_bboxes[col])

        return self.objects
