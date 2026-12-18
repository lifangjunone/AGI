const $=id=>document.getElementById(id),video=$('video'),scene=$('scene'),follow=$('follow'),capture=document.createElement('canvas');
let socket,media,timer,running=false,busy=false,epoch=0,revision=0,last=[],sentAt=0,frameImage,objectURL,sequence=0;
function say(s){$('status').textContent=s;}
function stop(){epoch++;running=false;busy=false;clearTimeout(timer);socket?.close();socket=null;media?.getTracks().forEach(t=>t.stop());media=null;video.pause();video.srcObject=null;video.removeAttribute('src');if(objectURL)URL.revokeObjectURL(objectURL);objectURL=null;$('start').disabled=false;$('stop').disabled=true;$('clear').disabled=true;$('file').value='';last=[];$('objects').replaceChildren();for(const c of [scene,follow])c.getContext('2d').clearRect(0,0,c.width,c.height);$('target').textContent='停止';$('advice').textContent='STOP';}
function command(data){if(socket?.readyState===1){revision++;socket.send(JSON.stringify({...data,revision}));}}
function sample(e){
 if(!running||e!==epoch)return;
 if(busy&&performance.now()-sentAt>30000){stop();say('推理超时，已停止');return;}
 if(!busy&&socket?.readyState===1&&video.videoWidth&&!video.paused){
  busy=true;sentAt=performance.now();capture.width=640;capture.height=Math.min(1280,Math.round(640*video.videoHeight/video.videoWidth));
  capture.getContext('2d').drawImage(video,0,0,capture.width,capture.height);
  frameImage=new Image();frameImage.src=capture.toDataURL('image/jpeg',.85);
  capture.toBlob(blob=>{if(blob&&running&&e===epoch&&socket?.readyState===1)socket.send(blob);else busy=false;},'image/jpeg',.85);
 }
 timer=setTimeout(()=>sample(e),10);
}
async function render(d,e){
 if(d.error){busy=false;say(d.error);return;}
 if(d.revision!==revision){busy=false;return;}
 await frameImage.decode();
 if(e!==epoch||!running){busy=false;return;}
 scene.width=d.width;scene.height=d.height;const c=scene.getContext('2d');c.drawImage(frameImage,0,0);
 if(d.mask){
  for(const p of d.contours){if(p.length<3)continue;c.beginPath();c.moveTo(...p[0]);p.slice(1).forEach(v=>c.lineTo(...v));c.closePath();c.lineWidth=3;c.strokeStyle='#57ffd2';c.stroke();}
 }
 last=d.objects;sequence=d.sequence;c.font='16px system-ui';c.lineWidth=2;
 for(const obj of last){const [x,y,x2,y2]=obj.box;c.strokeStyle='#57e0bf';c.strokeRect(x,y,x2-x,y2-y);c.fillStyle='#fff';c.fillText('点击选择 #'+obj.id,x+4,y+20);}
 $('objects').replaceChildren(...last.map(obj=>{const b=document.createElement('button');b.textContent='选择人物 #'+obj.id;b.onclick=()=>select([(obj.box[0]+obj.box[2])/2/d.width,(obj.box[1]+obj.box[3])/2/d.height]);return b;}));
 const fc=follow.getContext('2d');follow.width=640;follow.height=360;
 if(d.crop){const [x,y,x2,y2]=d.crop;fc.drawImage(frameImage,x,y,x2-x,y2-y,0,0,640,360);c.strokeStyle='#ffae64';c.strokeRect(x,y,x2-x,y2-y);}else fc.clearRect(0,0,640,360);
 $('target').textContent={tracked:'记忆跟踪中',lost:'目标丢失：需确认',selecting:'等待选人'}[d.status];$('advice').textContent=d.advice;$('timing').textContent=d.inference_ms+' ms';$('latency').textContent=Math.round(performance.now()-sentAt)+' ms';
 say(d.status==='tracked'?'Cutie 正在传播指定目标；绿色为目标边缘，橙色为取景框。':d.status==='lost'?'目标不可见，停止跟拍建议，请人工重新确认。':'点击画面中的孩子开始跟随；不会自动选择他人。');
 busy=false;
}
function select(point){command({action:'select',point,sequence});say('正在初始化指定目标…');}
scene.onclick=e=>{if(!running||!last.length)return;const r=scene.getBoundingClientRect(),s=Math.min(r.width/scene.width,r.height/scene.height);const x=(e.clientX-r.left-(r.width-scene.width*s)/2)/(scene.width*s),y=(e.clientY-r.top-(r.height-scene.height*s)/2)/(scene.height*s);if(x>=0&&x<=1&&y>=0&&y<=1)select([x,y]);};
async function connect(){await video.play();const e=epoch;socket=new WebSocket('ws://'+location.host+'/ws');socket.onopen=()=>{running=true;$('stop').disabled=false;$('clear').disabled=false;sample(e);};socket.onmessage=event=>render(JSON.parse(event.data),e).catch(()=>{busy=false;say('显示失败，请重新开启');});socket.onclose=()=>{if(e===epoch){stop();say('连接断开，已停止');}};socket.onerror=()=>say('GPU 连接失败');}
$('start').onclick=async()=>{stop();$('start').disabled=true;const e=epoch;try{media=await navigator.mediaDevices.getUserMedia({video:{width:640,height:480},audio:false});if(e!==epoch){media.getTracks().forEach(t=>t.stop());return;}video.srcObject=media;await connect();}catch(err){stop();say(err.message);}};
$('file').onchange=async()=>{const file=$('file').files[0];if(!file)return;stop();$('start').disabled=true;objectURL=URL.createObjectURL(file);video.src=objectURL;video.loop=false;try{await connect();}catch(err){stop();say(err.message);}};
$('stop').onclick=()=>{stop();say('已停止视频源、上传和跟拍建议');};
$('clear').onclick=()=>{command({action:'clear'});follow.getContext('2d').clearRect(0,0,follow.width,follow.height);$('advice').textContent='STOP';};
video.onended=()=>{stop();say('测试视频播放结束');};
document.addEventListener('visibilitychange',()=>{if(document.hidden&&running){stop();say('后台暂停，已停止上传');}});
window.addEventListener('pagehide',stop);
