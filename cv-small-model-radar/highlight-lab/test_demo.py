"""Synthetic moving-image regression, not a sports-accuracy benchmark."""
from pathlib import Path
import tempfile
import cv2
import numpy as np
from highlights import scan, export

root=Path(tempfile.mkdtemp(prefix="highlight-demo-test-"))
video=root/"moving.mp4"
image=cv2.resize(cv2.imread("/tmp/highlight-bus.jpg"),(480,640))
writer=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*"mp4v"),10,(480,640))
for i in range(150):
    moved=cv2.warpAffine(image,np.float32([[1,0,min(i*.15,22)],[0,1,0]]),(480,640))
    writer.write(moved)
writer.release()
plan=scan(video,root/"result",[.18,.6],sample_fps=2,clip_seconds=4)
assert plan["samples"] and plan["clips"],plan
movie=export(root/"result/plan.json",root/"result/highlights.mp4")
cap=cv2.VideoCapture(str(movie))
assert cap.isOpened() and cap.get(cv2.CAP_PROP_FRAME_COUNT)>0
cap.release()
print({"test":"synthetic moving image; not match footage","samples":len(plan["samples"]),
       "clips":len(plan["clips"]),"processing_seconds":plan["processing_seconds"],"output":str(movie)})
