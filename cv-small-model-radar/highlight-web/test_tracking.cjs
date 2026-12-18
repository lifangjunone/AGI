const assert=require('node:assert/strict');
const T=require('./tracking.js');
const feature=[[1,0],[1,0]];
const person=(x,y=0,appearance=feature)=>({box:[x,y,x+20,y+60],score:.9,cls:0,appearance});
let tracker=new T.Tracker(person(50),0);
// Same uniform elsewhere must not steal the clicked seed.
assert.equal(tracker.update([person(250),person(52)],.25).box[0],52);
assert.equal(tracker.update([],.5).ok,false);
assert.equal(tracker.update([person(56)],.75).ok,true);
assert.equal(tracker.update([] ,2.5).expired,true);
tracker=new T.Tracker(person(50),0);
assert.equal(tracker.update([person(49),person(51)],.25).ok,false);
assert.equal(tracker.update([person(50,0,[[0,1],[0,1]])],.25).ok,false);
const rows=Array.from({length:80},(_,i)=>({time:i*.25,ok:true,motion:0,ball_near:false,segment:1}));
rows[30].motion=3; // An isolated jitter should not create a highlight.
assert.equal(T.candidates(rows).length,0);
for(let i=25;i<45;i++)rows[i].motion=.9;
assert.ok(T.candidates(rows).length>0);
assert.ok(T.candidates(rows,'presence').length>0);
for(let i=30;i<50;i++)rows[i].ok=false;
assert.ok(T.candidates(rows).every(c=>c.coverage>=.85));
const split=rows.map(r=>({...r,ok:true,segment:r.time<10?1:2,motion:1}));
assert.ok(T.candidates(split).every(c=>!(c.start<10&&c.end>=10)));
assert.equal(T.nms([person(50),person(51),person(200)]).length,2);
assert.equal(T.ballNear([50,0,70,60],[{box:[72,40,76,44]}]),true);
const w=160,h=90;
let random=123;
const image=Float32Array.from({length:w*h},()=>{random=(random*1664525+1013904223)>>>0;return random>>>24;});
const moved=Float32Array.from({length:w*h},(_,i)=>{
  const x=i%w,y=Math.floor(i/w);return x>=3&&y>=2?image[(y-2)*w+x-3]:0;
});
assert.deepEqual(T.cameraShift(image,moved,w,h),[3,2]);
console.log('PASS: seed position, occlusion recovery, ambiguity, appearance, sustained candidates, segment boundaries, NMS, camera shift');
