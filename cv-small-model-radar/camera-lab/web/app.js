const $=id=>document.getElementById(id);
const video=$('video'), scene=$('scene'), cutout=$('cutout');
const capture=document.createElement('canvas');
let pendingFrame='',completedAt=0;
let socket,stream,running=false,timer,busy=false,sentAt=0,generation=0,selected=null,lastObjects=[],revision=0;
const say=text=>$('status').textContent=text;
const loadImage=src=>new Promise((resolve,reject)=>{const i=new Image();i.onload=()=>resolve(i);i.onerror=reject;i.src=src;});
function stop(){
  generation++;running=false;busy=false;clearTimeout(timer);
  if(socket){socket.close();socket=null;}
  if(stream){stream.getTracks().forEach(t=>t.stop());stream=null;}
  video.srcObject=null;selected=null;lastObjects=[];
  $('start').disabled=false;$('stop').disabled=true;$('clear').disabled=true;
  $('download').disabled=true;$('objects').replaceChildren();
  cutout.getContext('2d').clearRect(0,0,cutout.width,cutout.height);
  scene.getContext('2d').clearRect(0,0,scene.width,scene.height);
  $('empty').hidden=false;$('target').textContent='未选择';
}
async function sample(epoch){
  if(!running||epoch!==generation||document.hidden)return;
  if(busy&&performance.now()-sentAt>30000){stop();say('推理超过 30 秒，已停止摄像头；请检查 GPU 服务后重试。');return;}
  if(!busy&&socket?.readyState===1&&video.videoWidth){
    busy=true;sentAt=performance.now();
    capture.width=640;capture.height=Math.round(640*video.videoHeight/video.videoWidth);
    if(capture.height>1280){capture.width=Math.round(1280*video.videoWidth/video.videoHeight);capture.height=1280;}
    capture.getContext('2d').drawImage(video,0,0,capture.width,capture.height);
    pendingFrame=capture.toDataURL('image/jpeg',.8);
    capture.toBlob(blob=>{if(running&&epoch===generation&&socket?.readyState===1&&blob)socket.send(blob);else busy=false;},'image/jpeg',.8);
  }
  // Poll only while a frame is in flight; don't add a full sampling period
  // after the response. The next capture always uses the latest camera frame.
  const delay=busy?10:Math.max(0,1000/Number($('fps').value)-(performance.now()-sentAt));
  timer=setTimeout(()=>sample(epoch),delay);
}
async function render(data,epoch){
  if(data.error){busy=false;say(data.error);return;}
  if(data.revision!==revision){busy=false;return;}
  const frame=await loadImage(pendingFrame);
  const mask=data.mask?await loadImage('data:image/png;base64,'+data.mask):null;
  if(!running||epoch!==generation||data.revision!==revision){busy=false;return;}
  scene.width=data.width;scene.height=data.height;cutout.width=data.width;cutout.height=data.height;
  const c=scene.getContext('2d'),out=cutout.getContext('2d');
  c.drawImage(frame,0,0);out.clearRect(0,0,cutout.width,cutout.height);
  if(mask){
    out.drawImage(frame,0,0);
    const pixels=out.getImageData(0,0,data.width,data.height);
    const mc=document.createElement('canvas');mc.width=data.width;mc.height=data.height;
    const ctx=mc.getContext('2d');ctx.drawImage(mask,0,0);
    const m=ctx.getImageData(0,0,data.width,data.height);
    for(let i=0;i<pixels.data.length;i+=4)pixels.data[i+3]=m.data[i];
    out.putImageData(pixels,0,0);
    for(let i=0;i<m.data.length;i+=4){m.data[i+3]=m.data[i]>0?85:0;m.data[i]=255;m.data[i+1]=172;m.data[i+2]=98;}
    ctx.putImageData(m,0,0);c.drawImage(mc,0,0);
    // Draw the actual SAM silhouette, not just a detector rectangle.
    for(const path of data.contours||[]){
      if(path.length<3)continue;
      c.beginPath();c.moveTo(path[0][0],path[0][1]);
      for(const [x,y] of path.slice(1))c.lineTo(x,y);
      c.closePath();c.lineJoin='round';
      c.strokeStyle='#11221c';c.lineWidth=5;c.stroke();
      c.strokeStyle='#57ffd2';c.lineWidth=2.5;c.stroke();
    }
  }
  selected=data.selected;lastObjects=data.objects;
  c.lineWidth=2;c.font='15px system-ui';
  for(const d of data.objects){
    const [x,y,x2,y2]=d.box;c.strokeStyle=d.id===selected?'#ffac62':'#57e0bf';
    c.strokeRect(x,y,x2-x,y2-y);c.fillStyle='#101c18';c.fillRect(x,Math.max(0,y-23),Math.min(200,x2-x+65),23);
    c.fillStyle='#fff';c.fillText(`${d.label} #${d.id} ${Math.round(d.confidence*100)}%`,x+4,Math.max(17,y-6));
  }
  $('empty').hidden=true;
  $('objects').replaceChildren(...data.objects.map(d=>{
    const b=document.createElement('button');b.textContent=`${d.label} #${d.id}`;
    b.setAttribute('aria-pressed',String(d.id===selected));b.onclick=()=>{command({action:'select_id',id:d.id});say(`正在锁定 ${d.label} #${d.id} 并执行 SAM 分割…`);};return b;
  }));
  $('timing').textContent=`${data.inference_ms} ms / SAM ${data.sam_ms} ms`;
  const now=performance.now(),effective=completedAt?1000/(now-completedAt):0;completedAt=now;
  $('latency').textContent=`${Math.round(now-sentAt)} ms · ${effective.toFixed(1)} FPS`;
  $('target').textContent={tracked:`跟踪 #${selected}`,lost:`目标 #${selected} 丢失`,point:'单帧点分割',detecting:'检测中'}[data.status];
  $('download').disabled=!mask;busy=false;
  say(data.status==='lost'?'目标丢失，请重新选择；不会自动换成其它人。':data.status==='detecting'?'仅检测：当前未选择目标，点击物体或下方按钮才会执行 SAM。':data.mask?'SAM 分割已生效：绿色轮廓是像素边界，橙色框是锁定目标。':'目标已选择，但未生成遮罩；检查 SAM 开关或重新选择。');
}
function command(data){if(socket?.readyState===1){revision++;socket.send(JSON.stringify({...data,revision}));}}
function select(point){command({action:'select',point});}
$('scene').onclick=e=>{
  if(!running||!scene.width)return;
  const r=scene.getBoundingClientRect(), scale=Math.min(r.width/scene.width,r.height/scene.height);
  const x=(e.clientX-r.left-(r.width-scene.width*scale)/2)/(scene.width*scale);
  const y=(e.clientY-r.top-(r.height-scene.height*scale)/2)/(scene.height*scale);
  if(x>=0&&x<=1&&y>=0&&y<=1){
    const hits=lastObjects.filter(d=>d.box[0]/scene.width<=x&&x<=d.box[2]/scene.width&&d.box[1]/scene.height<=y&&y<=d.box[3]/scene.height);
    hits.sort((a,b)=>(a.box[2]-a.box[0])*(a.box[3]-a.box[1])-(b.box[2]-b.box[0])*(b.box[3]-b.box[1]));
    if(hits.length)command({action:'select_id',id:hits[0].id});else select([x,y]);
    say('正在选择目标并生成像素遮罩…');
  }
};
$('start').onclick=async()=>{
  $('start').disabled=true;const epoch=++generation;say('正在请求摄像头权限…');
  try{
    if(!navigator.mediaDevices?.getUserMedia)throw new Error('摄像头需要 HTTPS 或 localhost，请通过 SSH 转发打开。');
    const media=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:640},height:{ideal:480}},audio:false});
    if(epoch!==generation){media.getTracks().forEach(t=>t.stop());return;}
    stream=media;video.srcObject=stream;await video.play();
    socket=new WebSocket(`${location.protocol==='https:'?'wss':'ws'}://${location.host}/ws`);
    socket.onopen=()=>{running=true;$('stop').disabled=false;$('clear').disabled=false;command({action:'sam',enabled:$('sam').checked});sample(epoch);};
    socket.onmessage=e=>{render(JSON.parse(e.data),epoch).catch(()=>{busy=false;say('结果解码失败，请重新开启。');});};
    socket.onclose=()=>{if(epoch===generation){stop();say('GPU 连接已关闭，可重新开启。');}};
    socket.onerror=()=>say('无法连接 GPU 服务，请检查 SSH 转发。');
  }catch(error){stop();say(`未开启：${error.message}`);}
};
$('stop').onclick=()=>{stop();say('已停止：摄像头已关闭，不再上传视频帧。');};
$('clear').onclick=()=>{command({action:'clear'});selected=null;$('download').disabled=true;cutout.getContext('2d').clearRect(0,0,cutout.width,cutout.height);};
$('sam').onchange=()=>{command({action:'sam',enabled:$('sam').checked});if(!$('sam').checked){$('download').disabled=true;cutout.getContext('2d').clearRect(0,0,cutout.width,cutout.height);}};
$('download').onclick=()=>cutout.toBlob(blob=>{if(!blob)return;const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='sam-cutout.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&running){stop();say('页面进入后台，摄像头和上传已暂停；返回后请重新开启。');}});
window.addEventListener('pagehide',stop);
fetch('health').then(r=>r.json()).then(d=>$('device').textContent=d.device==='0'?'GPU / CUDA':'CPU').catch(()=>{$('device').textContent='服务不可用';say('GPU 服务尚未连通，请检查 SSH 转发。');});
