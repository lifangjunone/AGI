"""Short-term, per-camera tracking. IDs are not biometric identities."""
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment


def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2-x1) * max(0, y2-y1)
    aa = max(0, a[2]-a[0]) * max(0, a[3]-a[1])
    bb = max(0, b[2]-b[0]) * max(0, b[3]-b[1])
    return inter / max(aa + bb - inter, 1)


def appearance(image, box):
    x1, y1, x2, y2 = np.asarray(box, dtype=int)
    crop = image[max(0, y1):max(0, y2), max(0, x1):max(0, x2)]
    if not crop.size:
        return np.zeros(64, dtype=np.float32)
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1], None, [8, 8], [0, 180, 0, 256])
    return cv2.normalize(hist, hist).flatten()


class Tracker:
    def __init__(self):
        self.tracks = {}
        self.counter = 0
        self.previous_gray = None

    def update(self, image, detections):
        scale = min(1.0, 320/image.shape[1])
        gray = cv2.resize(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), None, fx=scale, fy=scale)
        predictions = {}
        for ident, old in self.tracks.items():
            shift = old.get("velocity", np.zeros(2))
            if self.previous_gray is not None and self.previous_gray.shape == gray.shape:
                region = np.zeros_like(gray)
                x1, y1, x2, y2 = (np.asarray(old["box"])*scale).astype(int)
                region[max(0,y1):min(gray.shape[0],y2),max(0,x1):min(gray.shape[1],x2)] = 255
                points = cv2.goodFeaturesToTrack(self.previous_gray, 40, .02, 5, mask=region)
                if points is not None and len(points) >= 4:
                    moved, valid, _ = cv2.calcOpticalFlowPyrLK(self.previous_gray, gray, points, None)
                    if moved is not None:
                        keep = valid.ravel() == 1
                        if keep.sum() >= 4:
                            shift = np.median((moved-points)[keep], axis=0).ravel()/scale
            predictions[ident] = np.asarray(old["box"]) + np.tile(shift, 2)
        ids = list(self.tracks)
        features = [appearance(image, d["box"]) for d in detections]
        costs = np.full((len(ids), len(detections)), 100.0)
        for i, ident in enumerate(ids):
            old = self.tracks[ident]
            for j, d in enumerate(detections):
                overlap = iou(predictions[ident], d["box"])
                similarity = float(np.dot(old["hist"], features[j]))
                if old["class_id"] == d["class_id"] and overlap > .15 and similarity > .35:
                    costs[i, j] = 1-overlap + .35*(1-similarity)
        matched = {}
        if costs.size:
            ii, jj = linear_sum_assignment(costs)
            matched = {int(j): ids[int(i)] for i, j in zip(ii, jj) if costs[i, j] < 2}
        for old in self.tracks.values():
            old["missed"] += 1
        current = []
        for j, d in enumerate(detections):
            ident = matched.get(j)
            if ident is None:
                self.counter += 1
                ident = self.counter
            old = self.tracks.get(ident)
            velocity = ((np.asarray(d["box"][:2])+d["box"][2:])/2 -
                        (np.asarray(old["box"][:2])+old["box"][2:])/2) if old else np.zeros(2)
            self.tracks[ident] = dict(d, hist=features[j], missed=0, velocity=velocity)
            current.append(dict(d, id=ident))
        self.tracks = {k: v for k, v in self.tracks.items() if v["missed"] <= 3}
        # Advance missed tracks too; don't associate against a stale box.
        for ident, old in self.tracks.items():
            if old["missed"]:
                old["box"] = predictions[ident].tolist()
        self.previous_gray = gray
        return current
