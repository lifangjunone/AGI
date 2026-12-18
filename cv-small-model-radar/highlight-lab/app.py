from pathlib import Path
import json
import cv2
import streamlit as st
from highlights import scan, export

st.set_page_config(page_title="个人高光候选 · 本地", layout="wide")
st.title("个人高光候选 · 电脑离线 Demo")
st.info("本机小模型分析，不上传视频。当前筛选运动/球接近候选，不识别已确认进球、助攻；长时身份准确性未验收。")
path = st.text_input("本机比赛视频绝对路径")
start = st.number_input("选人时刻（秒）", min_value=0.0, value=0.0)
col1,col2=st.columns(2)
x=col1.slider("目标点击位置 X（左→右）",0.0,1.0,.5)
y=col2.slider("目标点击位置 Y（上→下）",0.0,1.0,.5)
limit=st.number_input("本次分析秒数（先用短片验证）", min_value=10, value=120)
output=st.text_input("本机输出目录",str(Path(__file__).parent/"outputs/session"))
if path and Path(path).is_file():
    cap=cv2.VideoCapture(path);cap.set(cv2.CAP_PROP_POS_MSEC,start*1000);ok,frame=cap.read();cap.release()
    if ok:
        h,w=frame.shape[:2];cv2.circle(frame,(int(x*w),int(y*h)),10,(0,255,255),3)
        st.image(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB),caption="调整时刻和坐标，将黄色点放在指定孩子身上")
if st.button("本地生成候选"):
    try:
        if not Path(path).is_file():raise ValueError("请填写有效的本机视频")
        with st.spinner("本机扫描中，不上传视频…"):
            plan=scan(path,output,[x,y],start,2,limit)
        st.session_state["plan"]=plan
        st.session_state["plan_path"]=str(Path(output)/"plan.json")
    except Exception as exc:st.error(str(exc))
if "plan" in st.session_state:
    plan=st.session_state["plan"]
    st.write(f"分析耗时 {plan['processing_seconds']} 秒 · 候选 {len(plan['clips'])} 段")
    st.warning(plan["limitations"])
    selected=st.multiselect("保留哪些候选",range(len(plan["clips"])),default=list(range(len(plan["clips"]))),
                            format_func=lambda i:f"{plan['clips'][i]['start']}–{plan['clips'][i]['end']}s · 分数 {plan['clips'][i]['score']}")
    st.dataframe(plan["clips"])
    if st.button("导出所选片段"):
        try:
            destination=Path(st.session_state["plan_path"]).parent
            edited=dict(plan,clips=[plan["clips"][i] for i in selected])
            review=destination/"approved.json";review.write_text(json.dumps(edited,ensure_ascii=False,indent=2))
            with st.spinner("本机 FFmpeg 导出中…"):
                movie=export(review,destination/"highlights.mp4")
            st.video(str(movie));st.success(f"已保存 {movie}")
        except Exception as exc:st.error(str(exc))
