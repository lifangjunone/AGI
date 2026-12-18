const $=id=>document.getElementById(id),T=HighlightTracking;
const v=$('video'),canvas=$('frame'),ctx=canvas.getContext('2d',{willReadFrequently:true});
const small=document.createElement('canvas'),sctx=small.getContext('2d',{willReadFrequently:true});
const bg=document.createElement('canvas'),bctx=bg.getContext('2d',{willReadFrequently:true});
let session,url,people=[],peopleTime=0,selected=null,seed=null,selectionTime=0,rows=[],clips=[];
let busy=false,cancelled=false,downloadURL,previewEnd=null,scanEnd=null,segment=0,needsCorrection=false;
const say=t=>$('status').textContent=t;
ort.env.wasm.wasmPaths=new URL('vendor/',location.href).href;ort.env.wasm.numThreads=1;
async function model(){
  if(!session){say('下载模型与运行时（首次约 22MB）…');session=await ort.InferenceSession.create('models/yolo11n.onnx',{executionProviders:['wasm']});}
  return session;
}
function timeoutEvent(el,event,timeout=20000){
  return new Promise((resolve,reject)=>{
    const cleanup=()=>{clearTimeout(timer);el.removeEventListener(event,done);el.removeEventListener('error',fail);};
    const done=()=>{cleanup();resolve();},fail=()=>{cleanup();reject(Error('视频解码失败，请使用 H.264 MP4'));};
    const timer=setTimeout(()=>{cleanup();reject(Error('视频解码超时，请换 H.264 MP4'));},timeout);
    el.addEventListener(event,done,{once:true});el.addEventListener('error',fail,{once:true});
  });
}
async function seek(t){
  v.pause();t=T.clamp(t,0,Math.max(0,v.duration-.02));
  if(Math.abs(v.currentTime-t)<.01&&v.readyState>=2)return;
  const wait=timeoutEvent(v,'seeked');v.currentTime=t;await wait;
}
function snapshot(){
  if(canvas.width!==v.videoWidth||canvas.height!==v.videoHeight){canvas.width=v.videoWidth;canvas.height=v.videoHeight;}
  ctx.drawImage(v,0,0);
}
function mark(box,label,color='#ff9d54'){
  ctx.strokeStyle=color;ctx.lineWidth=Math.max(2,canvas.width/350);
  ctx.strokeRect(box[0],box[1],box[2]-box[0],box[3]-box[1]);
  ctx.font=`${Math.max(14,canvas.width/65)}px system-ui`;ctx.fillStyle=color;
  ctx.fillText(label,box[0]+3,Math.max(18,box[1]-5));
}
function drawPeople(){snapshot();people.forEach((d,i)=>mark(d.box,`人物 ${i+1}`,i===selected?'#ff9d54':'#20dbad'));}
function features(detections){
  const image=ctx.getImageData(0,0,canvas.width,canvas.height);
  return detections.filter(d=>d.cls===0).map(d=>({...d,appearance:T.appearance(image,d.box)}));
}
async function detectRegion([rx,ry,rw,rh]){
  const m=await model();small.width=320;small.height=320;sctx.fillStyle='#727272';sctx.fillRect(0,0,320,320);
  const scale=Math.min(320/rw,320/rh),w=Math.round(rw*scale),h=Math.round(rh*scale);
  const left=Math.floor((320-w)/2),top=Math.floor((320-h)/2);
  sctx.drawImage(v,rx,ry,rw,rh,left,top,w,h);
  const rgba=sctx.getImageData(0,0,320,320).data,input=new Float32Array(3*320*320);
  for(let i=0;i<320*320;i++)for(let c=0;c<3;c++)input[c*320*320+i]=rgba[i*4+c]/255;
  const tensor=new ort.Tensor('float32',input,[1,3,320,320]);
  const output=await m.run({[m.inputNames[0]]:tensor}),out=output[m.outputNames[0]],n=out.dims[2],d=out.data,all=[];
  for(let i=0;i<n;i++){
    let cls=0,score=0;
    for(let c=0;c<80;c++)if(d[(4+c)*n+i]>score){score=d[(4+c)*n+i];cls=c;}
    if((cls!==0&&cls!==32)||score<(cls===0?.25:.18))continue;
    const x=d[i],y=d[n+i],bw=d[2*n+i],bh=d[3*n+i];
    const box=[(x-bw/2-left)/scale+rx,(y-bh/2-top)/scale+ry,(x+bw/2-left)/scale+rx,(y+bh/2-top)/scale+ry]
      .map((p,k)=>T.clamp(p,0,k%2?v.videoHeight:v.videoWidth));
    // Discard boundary fragments from cropped detections.
    if((rx>0&&box[0]<=rx+2)||(ry>0&&box[1]<=ry+2)||
       (rx+rw<v.videoWidth-1&&box[2]>=rx+rw-2)||(ry+rh<v.videoHeight-1&&box[3]>=ry+rh-2))continue;
    if(box[2]-box[0]>2&&box[3]-box[1]>4)all.push({box,cls,score});
  }
  tensor.dispose();Object.values(output).forEach(t=>t.dispose());return all;
}
async function detect(box=null,initial=false){
  const w=v.videoWidth,h=v.videoHeight,all=await detectRegion([0,0,w,h]);
  if($('quality').value==='detail'){
    const regions=[];
    if(initial){
      for(const y of [0,h*.4])for(const x of [0,w*.4])regions.push([x,y,w*.6,h*.6]);
    }else if(box){
      const c=T.center(box),size=Math.min(Math.max(T.height(box)*3.5,160),Math.min(w,h));
      regions.push([T.clamp(c[0]-size/2,0,w-size),T.clamp(c[1]-size/2,0,h-size),size,size]);
    }
    for(const r of regions){if(cancelled&&busy)break;all.push(...await detectRegion(r));}
  }
  return T.nms(all);
}
function controls(on){
  busy=on;for(const id of ['file','start','duration','quality','mode','overlay'])$(id).disabled=on;
  $('seek').disabled=on||!url;$('scan').disabled=on||!seed;$('cancel').disabled=!on;
  $('export').disabled=on||!clips.length;$('plan').disabled=on||!clips.length;
  $('people').querySelectorAll('button').forEach(b=>b.disabled=on);
  $('clips').querySelectorAll('button,input').forEach(b=>b.disabled=on);v.controls=!on;
}
function renderPeople(){
  $('people').replaceChildren(...people.map((d,i)=>{
    const b=document.createElement('button');b.textContent='选择人物 '+(i+1);
    b.setAttribute('aria-pressed',String(i===selected));b.onclick=()=>choose(i);return b;
  }));
}
async function choose(i){
  if(busy)return;controls(true);
  try{
    await seek(peopleTime);selected=i;snapshot();seed=features([people[i]])[0];selectionTime=v.currentTime;
    drawPeople();renderPeople();
    say(needsCorrection?'已重新确认目标，点击“继续分析”保留之前结果。':
      `已锁定人物 ${i+1} 的位置和上下身外观，从 ${selectionTime.toFixed(1)} 秒开始。`);
  }catch(e){say(e.message);}finally{controls(false);}
}
function clearResults(){
  rows=[];clips=[];scanEnd=null;segment=0;needsCorrection=false;previewEnd=null;
  $('scan').textContent='3. 生成个人候选';$('clips').replaceChildren();$('progress').value=0;$('download').hidden=true;
}
async function locate(){
  if(busy)return;controls(true);cancelled=false;previewEnd=null;seed=null;selected=null;clearResults();
  try{
    await seek(Number($('start').value)||0);snapshot();
    people=(await detect(null,true)).filter(d=>d.cls===0);peopleTime=v.currentTime;drawPeople();renderPeople();
    say(people.length?'点击目标人物。精细模式已叠加分区放大检测。':'未检测到人物，请换清晰时刻或试精细模式。');
  }catch(e){say(e.message);}finally{controls(false);}
}
$('file').onchange=async()=>{
  const file=$('file').files[0];if(!file)return;clearResults();seed=null;people=[];renderPeople();
  controls(true);say('正在读取本地视频…');if(url)URL.revokeObjectURL(url);url=URL.createObjectURL(file);
  try{
    const loaded=timeoutEvent(v,'loadeddata');v.preload='auto';v.src=url;v.load();await loaded;
    if(!Number.isFinite(v.duration))throw Error('无法读取视频时长');
    $('start').value=0;controls(false);await locate();
  }catch(e){say(e.message+'；视频没有上传。');controls(false);}
};
$('seek').onclick=locate;
canvas.onclick=e=>{
  if(busy)return;const r=canvas.getBoundingClientRect();
  const x=(e.clientX-r.left)/r.width*canvas.width,y=(e.clientY-r.top)/r.height*canvas.height;
  const hits=people.map((d,i)=>({d,i})).filter(({d})=>x>=d.box[0]&&x<=d.box[2]&&y>=d.box[1]&&y<=d.box[3]);
  hits.sort((a,b)=>(a.d.box[2]-a.d.box[0])*(a.d.box[3]-a.d.box[1])-(b.d.box[2]-b.d.box[0])*(b.d.box[3]-b.d.box[1]));
  if(hits.length)choose(hits[0].i);
};
function background(){
  bg.width=160;bg.height=90;bctx.drawImage(v,0,0,160,90);
  const d=bctx.getImageData(0,0,160,90).data;
  return Float32Array.from({length:160*90},(_,i)=>(d[i*4]+d[i*4+1]*2+d[i*4+2])/4);
}
$('scan').onclick=async()=>{
  if(!seed||busy)return;
  if(!needsCorrection)clearResults();
  scanEnd=scanEnd??Math.min(v.duration,selectionTime+T.clamp(Number($('duration').value)||120,5,5400));
  segment++;const currentSegment=segment,tracker=new T.Tracker(seed,selectionTime);
  const step=$('quality').value==='detail'?.25:.5,start=selectionTime;
  controls(true);cancelled=false;previewEnd=null;needsCorrection=false;
  let priorBG=null,lastGoodTime=start,stopReason='',gaps=0,camera=[0,0];
  try{
    for(let t=start;t<scanEnd;t+=step){
      if(cancelled)break;
      await seek(t);snapshot();
      const detections=await detect(tracker.predict(t)),persons=features(detections);
      const currentBG=background(),shift=T.cameraShift(priorBG,currentBG,160,90);
      camera[0]+=shift[0]/160*canvas.width;camera[1]+=shift[1]/90*canvas.height;priorBG=currentBG;
      const target=t===start?{ok:true,box:seed.box,confidence:1,height:T.height(seed.box)}:tracker.update(persons,t);
      if(target.ok){
        const prior=rows.at(-1),old=prior?.ok&&prior.segment===currentSegment?T.center(prior.box):null;
        const c=T.center(target.box),dt=Math.max(step,t-lastGoodTime);
        const motion=old?Math.hypot(c[0]-old[0]-camera[0],c[1]-old[1]-camera[1])/target.height/dt:0;
        rows.push({time:t,ok:true,box:target.box.slice(),confidence:target.confidence,motion,
          ball_near:T.ballNear(target.box,detections.filter(d=>d.cls===32)),segment:currentSegment});
        lastGoodTime=t;camera=[0,0];snapshot();mark(target.box,`目标 · 关联分 ${Math.round(target.confidence*100)}`);
      }else{
        gaps++;rows.push({time:t,ok:false,segment:currentSegment});
        snapshot();mark(tracker.predict(t),'暂时丢失 · 不计入高光','#eacb66');
        if(target.expired){
          stopReason=`${t.toFixed(1)} 秒：${target.reason}，请在当前画面重新选人后继续。`;
          people=persons;peopleTime=v.currentTime;selected=null;seed=null;needsCorrection=true;drawPeople();renderPeople();break;
        }
      }
      $('progress').value=(t-start)/(scanEnd-start);
      say(`分析 ${t.toFixed(1)} / ${scanEnd.toFixed(1)} 秒 · ${step===.25?'精细 4FPS':'快速 2FPS'} · 暂失 ${gaps} 帧 · 视频不上传`);
      await new Promise(r=>setTimeout(r,0));
    }
    clips=T.candidates(rows,$('mode').value);renderClips();
    if(needsCorrection)$('scan').textContent='3. 继续分析';else if(!cancelled)$('progress').value=1;
    say((stopReason||(cancelled?'已取消；保留已分析结果。':'分析完成。'))+
      ` ${clips.length} 段候选。`+(clips.length?'请预览目标框核对人物。':'可切换“个人出镜”；证据不足时不强行生成高光。'));
  }catch(e){say('分析失败：'+e.message);}finally{controls(false);}
};
function rowAt(time){
  let lo=0,hi=rows.length-1;
  while(lo<=hi){const m=(lo+hi)>>1;if(rows[m].time<=time)lo=m+1;else hi=m-1;}
  const a=rows[hi],b=rows[lo];
  if(!a?.ok||time-a.time>.55)return null;
  if(b?.ok&&a.segment===b.segment&&b.time-a.time<.6){
    const f=T.clamp((time-a.time)/(b.time-a.time),0,1);return a.box.map((x,i)=>x+(b.box[i]-x)*f);
  }return a.box;
}
function paintPlayback(){snapshot();const box=rowAt(v.currentTime);if(box)mark(box,'目标');}
v.addEventListener('timeupdate',()=>{
  if(previewEnd!==null){paintPlayback();if(v.currentTime>=previewEnd){v.pause();previewEnd=null;}}
});
function renderClips(){
  $('clips').replaceChildren(...clips.map(c=>{
    const row=document.createElement('div');row.className='clip';
    const label=document.createElement('label'),check=document.createElement('input');
    check.type='checkbox';check.checked=c.keep;check.onchange=()=>c.keep=check.checked;
    label.append(check,document.createTextNode(`${c.start.toFixed(1)}–${c.end.toFixed(1)} 秒 · ${c.reason} · 跟踪覆盖 ${Math.round(c.coverage*100)}%`));
    const b=document.createElement('button');b.textContent='预览目标';
    b.onclick=async()=>{try{previewEnd=c.end;await seek(c.start);paintPlayback();await v.play();}catch(e){say(e.message);}};
    row.append(label,b);return row;
  }));
}
$('mode').onchange=()=>{if(rows.length){clips=T.candidates(rows,$('mode').value);renderClips();controls(false);say(`已重新筛选 ${clips.length} 段，无需重复推理。`);}};
$('cancel').onclick=()=>{cancelled=true;v.pause();say('正在取消，等待当前推理结束…');};
function save(blob,name){
  if(downloadURL)URL.revokeObjectURL(downloadURL);downloadURL=URL.createObjectURL(blob);
  $('download').href=downloadURL;$('download').download=name;$('download').textContent='下载 '+name;
  $('download').hidden=false;$('download').click();
}
$('plan').onclick=()=>save(new Blob([JSON.stringify({version:2,clips:clips.filter(c=>c.keep),samples:rows,
  warning:'运动/球接近候选，不是确认进球；关联分不是身份概率'},null,2)],{type:'application/json'}),'candidates.json');
$('export').onclick=async()=>{
  const keep=clips.filter(c=>c.keep);if(!keep.length){say('请保留至少一段');return;}
  if(!canvas.captureStream||!window.MediaRecorder){say('请用 Chrome/Edge 桌面版导出');return;}
  controls(true);cancelled=false;previewEnd=null;
  let recorder,stream,animation,chunks=[],done=0;const total=keep.reduce((s,c)=>s+c.end-c.start,0);
  try{
    const out=document.createElement('canvas'),scale=Math.min(1,1280/Math.max(v.videoWidth,v.videoHeight));
    out.width=Math.max(2,Math.round(v.videoWidth*scale/2)*2);out.height=Math.max(2,Math.round(v.videoHeight*scale/2)*2);
    const oc=out.getContext('2d');
    function frame(){
      oc.drawImage(v,0,0,out.width,out.height);const box=rowAt(v.currentTime);
      if($('overlay').checked&&box){
        oc.strokeStyle='#ff9d54';oc.lineWidth=3;
        oc.strokeRect(box[0]*out.width/v.videoWidth,box[1]*out.height/v.videoHeight,
          (box[2]-box[0])*out.width/v.videoWidth,(box[3]-box[1])*out.height/v.videoHeight);
      }
    }
    stream=out.captureStream(25);
    const mime=['video/webm;codecs=vp8','video/webm'].find(x=>MediaRecorder.isTypeSupported(x));
    if(!mime)throw Error('浏览器不支持 WebM 编码');
    recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:5000000});
    recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};const stopped=new Promise(r=>recorder.onstop=r);
    for(const [i,c] of keep.entries()){
      await seek(c.start);frame();if(i===0)recorder.start(1000);else recorder.resume();await v.play();
      await new Promise((resolve,reject)=>{
        let lastTime=v.currentTime,lastAdvance=performance.now();
        const tick=()=>{
          if(cancelled||v.currentTime>=c.end||v.ended){resolve();return;}
          if(v.currentTime!==lastTime){lastAdvance=performance.now();lastTime=v.currentTime;}
          if(performance.now()-lastAdvance>15000){reject(Error('播放停滞，请重试'));return;}
          frame();$('progress').value=(done+Math.max(0,v.currentTime-c.start))/total;
          say(`导出 ${i+1}/${keep.length} · 最长边 1280px · 无音频`);animation=requestAnimationFrame(tick);
        };tick();
      });
      cancelAnimationFrame(animation);v.pause();recorder.pause();done+=c.end-c.start;if(cancelled)break;
    }
    recorder.stop();await stopped;
    if(!cancelled){save(new Blob(chunks,{type:mime}),'personal-candidates.webm');$('progress').value=1;}
    say(cancelled?'导出已取消':'导出完成，WebM 无音频。');
  }catch(e){say('导出失败：'+e.message);}finally{
    cancelAnimationFrame(animation);v.pause();if(recorder&&recorder.state!=='inactive')recorder.stop();
    stream?.getTracks().forEach(t=>t.stop());controls(false);
  }
};
document.addEventListener('visibilitychange',()=>{if(document.hidden&&busy){cancelled=true;v.pause();}});
window.addEventListener('pagehide',()=>{cancelled=true;if(url)URL.revokeObjectURL(url);if(downloadURL)URL.revokeObjectURL(downloadURL);});
