/* Shared by browser and deterministic Node tests. */
(function(root){
  const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
  const center=b=>[(b[0]+b[2])/2,(b[1]+b[3])/2];
  const height=b=>Math.max(8,b[3]-b[1]);
  function iou(a,b){
    const area=Math.max(0,Math.min(a[2],b[2])-Math.max(a[0],b[0]))*Math.max(0,Math.min(a[3],b[3])-Math.max(a[1],b[1]));
    return area/Math.max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-area);
  }
  function nms(items){
    const kept=[];
    for(const d of [...items].sort((a,b)=>b.score-a.score))
      if(!kept.some(k=>k.cls===d.cls&&iou(k.box,d.box)>.45))kept.push(d);
    return kept;
  }
  const cosine=(a,b)=>a.reduce((sum,x,i)=>sum+x*b[i],0);
  // Separate torso/leg HSV histograms exclude outer grass/background pixels.
  function appearance(image,box){
    const {data,width,height:h}=image,result=[];
    for(const [lo,hi] of [[.16,.55],[.55,.94]]){
      const bins=new Array(56).fill(0);
      const x1=clamp(Math.round(box[0]+(box[2]-box[0])*.2),0,width-1);
      const x2=clamp(Math.round(box[2]-(box[2]-box[0])*.2),x1+1,width);
      const y1=clamp(Math.round(box[1]+(box[3]-box[1])*lo),0,h-1);
      const y2=clamp(Math.round(box[1]+(box[3]-box[1])*hi),y1+1,h);
      for(let y=y1;y<y2;y+=2)for(let x=x1;x<x2;x+=2){
        const p=(y*width+x)*4,r=data[p]/255,g=data[p+1]/255,b=data[p+2]/255;
        const max=Math.max(r,g,b),min=Math.min(r,g,b),delta=max-min,s=max?delta/max:0;
        let hue=0;
        if(delta)hue=(max===r?(g-b)/delta+(g<b?6:0):max===g?(b-r)/delta+2:(r-g)/delta+4)/6;
        const bin=s<.18?48+Math.min(7,Math.floor(max*8)):Math.min(11,Math.floor(hue*12))*4+Math.min(3,Math.floor(max*4));
        bins[bin]++;
      }
      const norm=Math.hypot(...bins)||1;
      result.push(bins.map(x=>x/norm));
    }
    return result;
  }
  const sim=(a,b)=>.6*cosine(a[0],b[0])+.4*cosine(a[1],b[1]);
  class Tracker{
    constructor(d,time){
      this.box=d.box.slice();this.reference=d.appearance;this.recent=d.appearance;
      this.time=time;this.velocity=[0,0];
    }
    predict(t){const dt=Math.min(1,t-this.time);return this.box.map((x,i)=>x+this.velocity[i%2]*dt);}
    update(items,time){
      const predicted=this.predict(time),pc=center(predicted),dt=Math.max(.01,time-this.time),h=height(this.box);
      const ranked=items.map(d=>{
        const c=center(d.box),distance=Math.hypot(c[0]-pc[0],c[1]-pc[1])/h;
        const app=.75*sim(d.appearance,this.reference)+.25*sim(d.appearance,this.recent);
        const scale=Math.abs(Math.log(height(d.box)/h));
        const score=.44*app+.38*Math.exp(-distance*1.4)+.13*iou(d.box,predicted)+.05*d.score;
        return {d,app,distance,scale,score};
      }).filter(x=>x.app>.52&&x.distance<1.2+Math.min(dt,1.5)*.7&&x.scale<.6).sort((a,b)=>b.score-a.score);
      const best=ranked[0],margin=ranked[1]?best.score-ranked[1].score:1;
      if(!best||best.score<.53||margin<.075)
        return {ok:false,reason:best&&margin<.075?'同队交叉 / 关联歧义':'目标暂时丢失',expired:dt>1.5};
      const c=center(best.d.box),old=center(this.box),velocity=[(c[0]-old[0])/dt,(c[1]-old[1])/dt];
      this.velocity=this.velocity.map((x,i)=>x*.5+velocity[i]*.5);
      this.box=best.d.box.slice();this.time=time;
      if(best.app>.8&&margin>.16)this.recent=best.d.appearance;
      return {ok:true,box:this.box,confidence:best.score,velocity,height:h};
    }
  }
  function ballNear(box,balls){
    return balls.some(({box:b})=>{
      const c=center(b),dx=Math.max(box[0]-c[0],0,c[0]-box[2]),dy=Math.max(box[1]-c[1],0,c[1]-box[3]);
      return Math.hypot(dx,dy)<height(box)*.4;
    });
  }
  // Sustained windows; never bridge a human-correction boundary.
  function candidates(rows,mode='action',maxClips=8){
    const windows=[],groups=new Map();
    for(const r of rows){if(!groups.has(r.segment))groups.set(r.segment,[]);groups.get(r.segment).push(r);}
    for(const group of groups.values()){
      const valid=group.filter(r=>r.ok);if(!valid.length)continue;
      const sums=[[0,0,0,0]];
      for(const r of group){
        const last=sums.at(-1);
        sums.push([last[0]+(r.ok?1:0),last[1]+(r.ok&&r.motion>.22?1:0),
          last[2]+(r.ok&&r.ball_near?1:0),last[3]+(r.ok?Math.min(1,r.motion/1.5):0)]);
      }
      let lo=0,hi=0;
      for(const r of valid){
      const start=Math.max(valid[0].time,r.time-4),end=Math.min(valid.at(-1).time,r.time+5);
      if(end-start<2)continue;
      while(lo<group.length&&group[lo].time<start)lo++;
      while(hi<group.length&&group[hi].time<=end)hi++;
      const counts=sums[hi].map((x,i)=>x-sums[lo][i]),coverage=counts[0]/(hi-lo);
      if(coverage<.85)continue;
      const active=counts[1]/counts[0],ball=counts[2]/counts[0],motion=counts[3]/counts[0];
      if(mode==='action'&&active<.22&&ball<.12)continue;
      const score=mode==='presence'?coverage:.5*motion+.3*ball+.2*active;
      windows.push({start,end,score,coverage,keep:true,segment:r.segment,
        reason:mode==='presence'?'目标稳定出镜':ball>=.12?'连续球接近（非确认触球）':'连续运动（非确认体育事件）'});
      }
    }
    const picked=[];
    for(const c of windows.sort((a,b)=>b.score-a.score))
      if(!picked.some(p=>c.start<p.end+1&&c.end>p.start-1)){picked.push(c);if(picked.length>=maxClips)break;}
    return picked.sort((a,b)=>a.start-b.start);
  }
  // Textured background block matching, robust median rejects moving players.
  function cameraShift(previous,current,w,h){
    if(!previous)return [0,0];
    const shifts=[];
    for(let y=14;y<h-14;y+=18)for(let x=14;x<w-14;x+=22){
      let sum=0,sq=0;
      for(let j=-3;j<=3;j++)for(let i=-3;i<=3;i++){const p=previous[(y+j)*w+x+i];sum+=p;sq+=p*p;}
      if(sq/49-(sum/49)**2<90)continue;
      let best=Infinity,second=Infinity,bx=0,by=0;
      for(let dy=-7;dy<=7;dy++)for(let dx=-7;dx<=7;dx++){
        let sad=0;
        for(let j=-3;j<=3;j+=2)for(let i=-3;i<=3;i+=2)sad+=Math.abs(previous[(y+j)*w+x+i]-current[(y+j+dy)*w+x+i+dx]);
        if(sad<best){second=best;best=sad;bx=dx;by=dy;}else second=Math.min(second,sad);
      }
      if(best/16<25&&second>best*1.08+2&&Math.abs(bx)<7&&Math.abs(by)<7)shifts.push([bx,by]);
    }
    if(shifts.length<4)return [0,0];
    return [0,1].map(k=>shifts.map(p=>p[k]).sort((a,b)=>a-b)[Math.floor(shifts.length/2)]);
  }
  const api={clamp,center,height,iou,nms,appearance,Tracker,ballNear,candidates,cameraShift};
  if(typeof module!=='undefined')module.exports=api;else root.HighlightTracking=api;
})(globalThis);
