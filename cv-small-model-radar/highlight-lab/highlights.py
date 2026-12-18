"""Offline candidate generator. Activity ≠ a confirmed sporting highlight."""
import argparse
import html
import json
import subprocess
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

ROOT = Path(__file__).resolve().parent


def detect(session, frame):
    h, w = frame.shape[:2]
    scale = min(320/w, 320/h)
    nw, nh = round(w*scale), round(h*scale)
    left, top = (320-nw)//2, (320-nh)//2
    canvas = np.full((320,320,3),114,np.uint8)
    canvas[top:top+nh,left:left+nw] = cv2.resize(frame,(nw,nh))
    x = cv2.cvtColor(canvas,cv2.COLOR_BGR2RGB).transpose(2,0,1)[None].astype(np.float32)/255
    pred = session.run(None,{session.get_inputs()[0].name:x})[0][0].T
    boxes, scores, classes = [], [], []
    for row in pred:
        cls = int(row[4:].argmax()); score = float(row[4+cls])
        if cls not in (0,32) or score < (.3 if cls==0 else .2):
            continue
        cx,cy,bw,bh = row[:4]
        box = [(cx-bw/2-left)/scale,(cy-bh/2-top)/scale,bw/scale,bh/scale]
        boxes.append(box);scores.append(score);classes.append(cls)
    result = []
    for cls in (0,32):
        subset = [i for i,c in enumerate(classes) if c==cls]
        ids = cv2.dnn.NMSBoxes([boxes[i] for i in subset],[scores[i] for i in subset],.2,.5)
        for j in np.asarray(ids).flatten():
            i = subset[int(j)];x,y,bw,bh=boxes[i]
            result.append({"box":np.clip([x,y,x+bw,y+bh],[0,0,0,0],[w,h,w,h]).tolist(),
                           "cls":cls,"score":scores[i]})
    return result


def signature(frame,box):
    x,y,x2,y2=map(int,box)
    crop=frame[y:y2,x:x2]
    if not crop.size:return np.zeros(64,np.float32)
    hist=cv2.calcHist([cv2.cvtColor(crop,cv2.COLOR_BGR2HSV)],[0,1],None,[8,8],[0,180,0,256])
    return cv2.normalize(hist,hist).flatten()


def scan(video, output, point, start=0, sample_fps=2, max_seconds=None, count=8, clip_seconds=10):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    session=ort.InferenceSession(str(ROOT/"models/yolo11n.onnx"),providers=["CPUExecutionProvider"])
    cap=cv2.VideoCapture(str(video));fps=cap.get(cv2.CAP_PROP_FPS)
    total=cap.get(cv2.CAP_PROP_FRAME_COUNT);duration=total/fps
    if not cap.isOpened() or fps<=0:raise ValueError("无法打开视频")
    finish=min(duration,start+max_seconds) if max_seconds else duration
    step=max(1,round(fps/sample_fps));begin=round(start*fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES,begin)
    anchor=None;previous=None;previous_t=None;rows=[];since_seen=0
    wall=time.perf_counter()
    # Sequential grab/read, no full-video frame buffer or repeated timestamp seeks.
    for index in range(begin,int(finish*fps)):
        if (index-begin)%step:
            if not cap.grab():break
            continue
        ok,frame=cap.read()
        if not ok:break
        t=index/fps;h,w=frame.shape[:2];dets=detect(session,frame)
        people=[d for d in dets if d["cls"]==0];target=None
        if anchor is None:
            hits=[d for d in people if d["box"][0]<=point[0]*w<=d["box"][2] and d["box"][1]<=point[1]*h<=d["box"][3]]
            if not hits:
                cap.release();raise ValueError("所选起始帧没有检测到点击人物；请换清晰时刻或目标位置")
            target=min(hits,key=lambda d:(d["box"][2]-d["box"][0])*(d["box"][3]-d["box"][1]))
            anchor=signature(frame,target["box"])
        elif previous is not None and since_seen<2:
            ranked=[]
            for d in people:
                b=np.array(d["box"]);center=(b[:2]+b[2:])/2
                distance=np.linalg.norm(center-previous)/max(w,h)
                sim=float(np.dot(signature(frame,b),anchor))
                if distance<.18 and sim>.6:ranked.append((sim-distance*2,d))
            ranked.sort(key=lambda item:item[0],reverse=True)
            if ranked and (len(ranked)==1 or ranked[0][0]-ranked[1][0]>.08):
                target=ranked[0][1]
        if not target:
            since_seen+=1;rows.append({"time":t,"status":"needs_confirmation","score":0})
            continue
        b=np.array(target["box"]);center=(b[:2]+b[2:])/2
        movement=0 if previous is None else float(np.linalg.norm(center-previous)/max(w,h)/max(t-previous_t,.1))
        ball=any(np.linalg.norm((np.array(d["box"][:2])+d["box"][2:])/2-center)<max(b[2]-b[0],b[3]-b[1])*1.2 for d in dets if d["cls"]==32)
        score=min(1,movement*12)+(.4 if ball else 0)
        rows.append({"time":round(t,3),"status":"candidate","score":round(score,3),"motion":round(movement,3),"ball_near":ball,"box":b.tolist()})
        previous,previous_t,since_seen=center,t,0
    cap.release()
    candidates=sorted((r for r in rows if r["status"]=="candidate" and r["score"]>.1),key=lambda r:r["score"],reverse=True)
    clips=[]
    for row in candidates:
        a=max(start,row["time"]-clip_seconds*.6);b=min(finish,a+clip_seconds)
        window=[r for r in rows if a<=r["time"]<=b]
        if not window or any(r["status"]!="candidate" for r in window):continue
        if any(a<c["end"] and b>c["start"] for c in clips):continue
        clips.append({"start":round(a,3),"end":round(b,3),"score":row["score"],"reason":"球接近/运动候选（非已确认进球等事件）"})
        if len(clips)>=count:break
    clips.sort(key=lambda c:c["start"])
    plan={"input":str(Path(video).resolve()),"duration":duration,"scan_seconds":finish-start,
          "processing_seconds":round(time.perf_counter()-wall,2),"clips":clips,"samples":rows,
          "limitations":"稀疏短时外观关联，非90分钟身份保证；不确定后停止关联；动作候选不等于体育高光"}
    (output/"plan.json").write_text(json.dumps(plan,ensure_ascii=False,indent=2))
    items="".join(f'<li>{c["start"]}–{c["end"]}s · {html.escape(c["reason"])}</li>' for c in clips)
    (output/"review.html").write_text('<meta charset="utf-8"><h1>个人高光候选审查</h1><p>'+html.escape(plan["limitations"])+'</p><ul>'+items+'</ul><p>删除不正确候选后再导出；plan.json 可编辑。</p>')
    return plan


def export(plan_path,output):
    plan_path=Path(plan_path);plan=json.loads(plan_path.read_text());output=Path(output)
    if output.exists():raise ValueError("输出已存在，不覆盖")
    if not plan["clips"]:raise ValueError("没有可靠候选，不生成伪高光")
    parts=[]
    for i,c in enumerate(plan["clips"]):
        part=plan_path.parent/f"clip-{i:03d}.mp4"
        subprocess.run(["ffmpeg","-n","-v","error","-ss",str(c["start"]),"-i",plan["input"],"-t",str(c["end"]-c["start"]),
                        "-map","0:v:0","-map","0:a?","-c:v","libx264","-preset","veryfast","-crf","22","-c:a","aac",str(part)],check=True)
        parts.append(part)
    # Filter concat avoids unsafe path quoting in a concat manifest.
    cmd=["ffmpeg","-n","-v","error"]
    for p in parts:cmd+=["-i",str(p)]
    audio = all(subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0",
                  "-show_entries","stream=index","-of","csv=p=0",str(p)],text=True).strip() for p in parts)
    filt="".join(f"[{i}:v:0]"+(f"[{i}:a:0]" if audio else "") for i in range(len(parts)))
    filt+=f"concat=n={len(parts)}:v=1:a={int(audio)}[v]"+("[a]" if audio else "")
    maps=["-map","[v]"]+(["-map","[a]","-c:a","aac"] if audio else [])
    subprocess.run(cmd+["-filter_complex",filt]+maps+["-c:v","libx264","-preset","veryfast",str(output)],check=True)
    return output


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("video");p.add_argument("--output",required=True);p.add_argument("--point",nargs=2,type=float,required=True)
    p.add_argument("--start",type=float,default=0);p.add_argument("--max-seconds",type=float);p.add_argument("--sample-fps",type=float,default=2)
    a=p.parse_args()
    if a.sample_fps<=0 or not all(0<=v<=1 for v in a.point):p.error("采样率或坐标无效")
    print(json.dumps(scan(a.video,a.output,a.point,a.start,a.sample_fps,a.max_seconds),ensure_ascii=False)[:1200])
