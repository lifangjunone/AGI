import cv2
import numpy as np
from server import Session

image = cv2.resize(cv2.imread("../cv-camera-lab/test-assets/bus.jpg"), (480,640))
s = Session()
def send(frame):
    return s.process(cv2.imencode(".jpg",frame)[1].tobytes())
r = send(image)
person = r["objects"][0]
s.pending = person["box"]
s.init_frame = s.last
areas = []
centers = []
for dx in (0,5,10,15,20,25):
    frame = cv2.warpAffine(image,np.float32([[1,0,dx],[0,1,0]]),(480,640))
    r = send(frame)
    assert r["status"]=="tracked" and r["mask"] and r["crop"],r
    assert "hardware" not in r
    centers.append((r["crop"][0]+r["crop"][2])/2)
    areas.append(len(r["contours"]))
    print("memory frame",s.processor.curr_ti,"ms",r["inference_ms"],"crop",r["crop"])
assert s.processor.curr_ti>=6
assert centers[-1]>centers[0]+2,centers
print("Continuous memory propagation + moving crop passed",centers)
