import unittest
import numpy as np
from tracking import Tracker


class TrackingTests(unittest.TestCase):
    def test_fast_motion_and_short_dropout(self):
        rng = np.random.default_rng(12)
        texture = rng.integers(0, 255, (30, 30, 3), dtype=np.uint8)
        tracker = Tracker()
        ids = []
        for i in range(8):
            frame = np.zeros((100, 220, 3), np.uint8)
            x = 10 + i*18
            frame[30:60,x:x+30] = texture
            detections = [] if i == 4 else [{"box":[x,30,x+30,60], "class_id":0}]
            current = tracker.update(frame, detections)
            if current:
                ids.append(current[0]["id"])
        self.assertEqual(len(set(ids)), 1, ids)

    def test_motion_and_loss(self):
        frame = np.full((100, 100, 3), (20, 100, 200), np.uint8)
        tracker = Tracker()
        det = {"box": [10, 10, 40, 40], "class_id": 1}
        first = tracker.update(frame, [det])[0]["id"]
        moved = dict(det, box=[14, 12, 44, 42])
        self.assertEqual(tracker.update(frame, [moved])[0]["id"], first)
        for _ in range(4):
            tracker.update(frame, [])
        self.assertNotEqual(tracker.update(frame, [moved])[0]["id"], first)

    def test_classes_never_merge(self):
        frame = np.ones((100, 100, 3), np.uint8)
        tracker = Tracker()
        first = tracker.update(frame, [{"box": [10, 10, 40, 40], "class_id": 1}])[0]["id"]
        second = tracker.update(frame, [{"box": [10, 10, 40, 40], "class_id": 2}])[0]["id"]
        self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main()
