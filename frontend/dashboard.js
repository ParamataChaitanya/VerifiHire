export default function({parentElement:root}){
 const $=s=>root.querySelector(s);
 const canvas=$('#orb');if(canvas.dataset.drawn)return canvas.cleanup;
 canvas.dataset.drawn='1';
 const ctx=canvas.getContext('2d'),tau=2*Math.PI;
 ctx.translate(700,700);ctx.scale(2,2);ctx.globalCompositeOperation='lighter';
 let seed=6573;
 const rand=()=>((seed=seed*16807%2147483647)/2147483647);
 function halo(x,y,r,c){let g=ctx.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,c);g.addColorStop(1,'rgba(0,60,200,0)');ctx.fillStyle=g;ctx.fillRect(x-r,y-r,2*r,2*r)}
 function dot(x,y,size,alpha){ctx.beginPath();ctx.arc(x,y,size,0,tau);ctx.fillStyle='rgba(47,175,255,'+alpha+')';ctx.fill()}
 halo(0,0,320,'#00358161');halo(0,0,95,'#0088ffa8');halo(0,0,45,'#05beffda');
 for(let i=0;i<530;i++){
  const a=i*2.4,r=170+rand()*155,x=Math.cos(a),y=Math.sin(a);
  ctx.beginPath();ctx.moveTo(x*(20+rand()*150),y*(20+rand()*150));ctx.lineTo(r*x,r*y);
  ctx.strokeStyle='rgba(41,158,255,'+(.12+rand()*.34)+')';ctx.lineWidth=.25+rand()*.55;ctx.stroke();
  halo(x*r,y*r,6,'#0088f060');dot(r*x,r*y,.5+rand()*2,.45+rand()*.52);
  for(let j=0;j<6;j++){let q=rand()**2*r;dot(q*x,q*y,rand()*1.45,.22+rand()*.65)}
 }
 for(let n=0;n<58;n++){
  let phase=n/58*tau;ctx.beginPath();
  for(let j=0;j<=540;j++){
   let a=j/540*tau,r=163+18*Math.sin(phase+9*a)+11*Math.sin(a*21+phase*2)+7*Math.sin(38*a-phase*3)+3*Math.cos(a*62+phase);
   let x=Math.cos(a)*r,y=Math.sin(a)*r;
   ctx.lineTo(x,y)
  }
  ctx.lineWidth=.65;ctx.strokeStyle='rgba(6,127,242,.29)';ctx.stroke()
 }
 for(let i=0;i<5200;i++){
  const a=rand()*tau,r=163+Math.sin(9*a)*8+(rand()+rand()-1)*36;
  dot(r*Math.cos(a),r*Math.sin(a),rand()*1.55,rand()*.77)
 }
 const sky=$('#sky'),c=sky.getContext('2d'),scene=$('.scene');
 let x=-500,y=-500,t=0,id,last=0;
 const reduce=matchMedia('(prefers-reduced-motion: reduce)');
 const stars=Array.from({length:125},()=>[rand(),rand(),rand()*6.28]);
 function draw(now){
  if(now-last<33&&!reduce.matches){id=requestAnimationFrame(draw);return}
  last=now;t+=.012;
  let w=scene.clientWidth,h=scene.clientHeight;
  if(sky.width!==w||sky.height!==h){sky.width=w;sky.height=h}
  c.clearRect(0,0,w,h);
  const pts=stars.map(([u,v,a])=>{
    let px=u*w+Math.sin(t+a)*14,py=v*h+Math.cos(t+a)*16;
    const dx=px-x,dy=py-y,near=Math.max(0,1-Math.hypot(dx,dy)/170);
    px+=dx*near*.45;py+=dy*near*.45;
    c.fillStyle='rgba(95,187,255,'+(.25+near*.7)+')';c.beginPath();c.arc(px,py,1+near*1.6,0,tau);c.fill();
    return [px,py,near];
  });
  for(let i=0;i<pts.length;i++)for(let j=0;j<i;j++){
    const [px,py,n]=pts[i],[qx,qy]=pts[j],d=(px-qx)**2+(py-qy)**2;
    if(d>11000)continue;
    c.strokeStyle='rgba(81,158,252,'+((1-d/11000)*(.12+n*.6))+')';c.beginPath();c.moveTo(px,py);c.lineTo(qx,qy);c.stroke()
  }
  if(!reduce.matches)id=requestAnimationFrame(draw)
 }
 const move=e=>{
  if(reduce.matches)return;
  const r=scene.getBoundingClientRect();x=e.clientX-r.left;y=e.clientY-r.top;
  scene.style.setProperty('--x',x+'px');scene.style.setProperty('--y',y+'px');
  canvas.style.translate=((x/r.width-.5)*30)+'px '+((y/r.height-.5)*22)+'px'
 };
 const leave=()=>{x=y=-500;canvas.style.translate='0 0';scene.style.removeProperty('--x')};
 window.addEventListener('pointermove',move,{passive:true});
 document.addEventListener('pointerleave',leave);
 draw(100);
 canvas.cleanup=()=>{
  cancelAnimationFrame(id);
  window.removeEventListener('pointermove',move);
  document.removeEventListener('pointerleave',leave);
 };
 return canvas.cleanup
}
