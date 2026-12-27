{
const $=id=>document.getElementById(id),still=matchMedia('(prefers-reduced-motion:reduce)').matches;
const cards=[...document.querySelectorAll('.card')];

/* cards slide open as they arrive, and tilt under the pointer */
if(!still){
 const seen=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.remove('wait');seen.unobserve(e.target)}}),{rootMargin:'0px 0px -8% 0px'});
 cards.forEach(c=>{if(c.getBoundingClientRect().top>innerHeight){c.classList.add('wait');seen.observe(c)}
  c.addEventListener('pointermove',e=>{const b=c.querySelector('.cover').getBoundingClientRect();c.style.setProperty('--x',((e.clientX-b.left)/b.width-.5)*2);c.style.setProperty('--y',Math.max(-1,Math.min(1,((e.clientY-b.top)/b.height-.5)*2)))})});
}

/* drawings only move while on screen */
const live=new IntersectionObserver(es=>es.forEach(e=>e.target.classList.toggle('off',!e.isIntersecting)),{rootMargin:'60px'});
document.querySelectorAll('.cover').forEach(c=>live.observe(c));

/* filters */
const bar=$('filters');
if(bar){bar.hidden=false;let filter='all';
 const show=()=>{$('grid').className=filter==='all'?'':'flat';cards.forEach(c=>{c.style.display=filter==='all'||c.dataset.g===filter?'':'none';c.classList.remove('wait')});bar.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.f===filter))};
 bar.onclick=e=>{const b=e.target.closest('button');if(!b||b.dataset.f===filter)return;filter=b.dataset.f;document.startViewTransition&&!still?document.startViewTransition(show):show()};
}

/* contact form: sent in place; without JavaScript it posts normally */
const mail=$('mail');
if(mail)mail.onsubmit=async e=>{e.preventDefault();const b=mail.querySelector('button'),p=mail.querySelector('[role=status]'),d=mail.dataset;b.disabled=true;p.textContent=d.wait;
 let ok=false;try{const r=await fetch(mail.action,{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(mail)))});ok=r.ok&&(await r.json()).success}catch{}
 p.textContent=ok?d.ok:d.no;b.disabled=false;if(ok)mail.reset()};

/* hero: the real notebook rank history */
const data=$('rank');
if(data){const K=JSON.parse(data.textContent);
const day=d=>new Date(d+'T12:00').toLocaleDateString(K.locale,{day:'numeric',month:'long',year:'numeric'});
const H=K.history,hero=$('hero'),svg=$('climb'),tag=$('tag'),num=tag.querySelector('b'),cap=tag.querySelector('span');
const lo=Math.min(...H.map(d=>d[1])),hi=Math.max(...H.map(d=>d[1]));
let ball=null,pts=[],pos=still?1:0,free=still;
const measure=()=>{const w=svg.clientWidth,h=svg.clientHeight,edge=Math.max(30,w*.045),low=h*.86,top=Math.min(h*.5,Math.max(130,h*.36));pts=H.map((d,i)=>[i/(H.length-1)*(w-edge),low-(hi-d[1])/(hi-lo||1)*(low-top)]);pts.w=w;pts.h=h;hike();ball&&ball.fit()};
const hike=()=>{const f=pos*(H.length-1),i=Math.min(H.length-2,Math.floor(f)),u=f-i,a=pts[i],b=pts[i+1],x=a[0]+(b[0]-a[0])*u,y=a[1]+(b[1]-a[1])*u;
 const path=pts.slice(0,i+1).concat([[x,y]]).map((q,j)=>(j?'L':'M')+q[0].toFixed(1)+' '+q[1].toFixed(1)).join(''),all=pts.map((q,j)=>(j?'L':'M')+q[0].toFixed(1)+' '+q[1].toFixed(1)).join('');
 $('ridge').setAttribute('d',path);$('land').setAttribute('d',all+`H${pts.w}V${pts.h}H0Z`);
 for(const id of['dot','halo']){$(id).setAttribute('cx',x);$(id).setAttribute('cy',y)}
 const k=u>.5?i+1:i;num.textContent=Math.round(H[i][1]+(H[i+1][1]-H[i][1])*u);cap.textContent=k===H.length-1?K.label:day(H[k][0]);
 const end=pts[pts.length-1];tag.style.transform=`translate(${Math.min(pts.w-18,end[0]+14)-tag.offsetWidth}px,${hero.clientHeight-pts.h+end[1]-tag.offsetHeight-30}px)`};
let goal=1,run=0;const glide=()=>{pos+=(goal-pos)*.16;if(Math.abs(goal-pos)<.0008){pos=goal;run=0}else requestAnimationFrame(glide);hike()};
const go=g=>{goal=g;if(still){pos=g;hike()}else if(!run){run=1;requestAnimationFrame(glide)}};
const intro=t0=>{const step=t=>{const u=Math.max(0,Math.min(1,(t-t0)/2300));pos=u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2;hike();u<1?requestAnimationFrame(step):free=true};requestAnimationFrame(step)};
hero.addEventListener('pointermove',e=>{if(!free||e.target.closest('a,button'))return;const b=svg.getBoundingClientRect();if(e.clientY<b.top){if(goal!==1)go(1);return}go(Math.max(0,Math.min(1,(e.clientX-b.left)/pts[pts.length-1][0])))});
for(const ev of['pointerleave','pointercancel'])hero.addEventListener(ev,()=>free&&go(1));


const heroSize=new ResizeObserver(measure);heroSize.observe(svg);measure();
document.fonts&&document.fonts.ready.then(hike);
if(!still)intro(performance.now()+350);

/* portrait: a ball that falls in, knocks the letters of the name and rolls down the rank line. Drag to throw, tap to hop */
const me=$('me');
if(me&&!still){
 const h1=hero.querySelector('h1'),G=2300,cap=(v,m)=>Math.max(-m,Math.min(m,v));
 const L=[...h1.querySelectorAll('i')].map(el=>({el,x:0,y:0,a:0,vx:0,vy:0,va:0}));
 let R=60,W=0,T=[],valley=0,x=0,y=0,vx=0,vy=0,a=0,va=0,held=null,inside=false,ground=false,calm=0,on=0,last=0,left=0,live=false;
 const fit=()=>{R=me.offsetWidth/2;W=hero.clientWidth;const dy=hero.clientHeight-pts.h,F=parseFloat(getComputedStyle(h1).fontSize);
  T=pts.map(q=>[q[0],q[1]+dy]);T.unshift([-200,T[0][1]]);T.push([W+200,T[T.length-1][1]]);
  const low=Math.max(...T.map(q=>q[1])),deep=T.filter(q=>q[1]>low-14);valley=(deep[0][0]+deep[deep.length-1][0])/2;
  for(const l of L){let e=l.el,ox=0,oy=0;while(e&&e!==hero){ox+=e.offsetLeft;oy+=e.offsetTop;e=e.offsetParent}
   const c=l.el.textContent;l.l=ox;l.r=ox+l.el.offsetWidth;l.t=oy+F*(/[A-Z]/.test(c)?.1:.28);l.b=oy+F*(c==='g'?.98:.8)}
  if(live){x=Math.max(R,Math.min(W-R,x));wake()}};
 const knock=(i,ix,iy)=>[[i,1],[i-1,.35],[i+1,.35]].forEach(([k,f])=>{const l=L[k];if(l&&l.el.parentNode===L[i].el.parentNode){l.vx+=cap(ix,900)*f*.45;l.vy+=cap(iy,900)*f*.45;l.va+=cap(ix+iy*.4,700)*f*.03}});
 const near=l=>{const px=Math.max(l.l,Math.min(l.r,x)),py=Math.max(l.t,Math.min(l.b,y)),dx=x-px,dy=y-py,d=Math.hypot(dx,dy);return d<R?[dx,dy,d]:null};
 const step=h=>{
  if(held){const k=Math.min(1,h*28),ox=x,oy=y;x+=(held.x-x)*k;y+=(held.y-y)*k;vx+=((x-ox)/h-vx)*.12;vy+=((y-oy)/h-vy)*.12}
  else{vy+=G*h;if(ground){const d=valley-x;if(Math.abs(d)>R*.6)vx+=Math.sign(d)*420*h;else vx-=vx*2.4*h}x+=vx*h;y+=vy*h}
  if(x<R){x=R;vx=Math.abs(vx)*.7}if(x>W-R){x=W-R;vx=-Math.abs(vx)*.7}if(y<R&&vy<0){y=R;vy=-vy*.6}
  /* letters: a fast ball bounces off, a slow one slips past in front so it can never get stuck on the name */
  let touch=false;
  L.forEach((l,i)=>{const n=near(l);if(!n)return;touch=true;if(inside)return;
   const d=n[2]||1,nx=n[2]?n[0]/d:0,ny=n[2]?n[1]/d:-1,v=vx*nx+vy*ny;
   if(v<-230){knock(i,-nx*-v,-ny*-v);if(!held){x+=nx*(R-n[2]);y+=ny*(R-n[2]);vx-=1.62*v*nx;vy-=1.62*v*ny;va+=vx/R*.3}}else inside=true});
  if(!touch)inside=false;
  /* the rank line */
  ground=false;let best=null;
  for(let i=1;i<T.length;i++){const p=T[i-1],q=T[i];if(q[0]<x-R||p[0]>x+R)continue;
   const ex=q[0]-p[0],ey=q[1]-p[1],u=Math.max(0,Math.min(1,((x-p[0])*ex+(y-p[1])*ey)/(ex*ex+ey*ey||1))),dx=x-p[0]-ex*u,dy=y-p[1]-ey*u,d=Math.hypot(dx,dy);
   const under=x>=p[0]&&x<=q[0]&&y>p[1]+ey*(x-p[0])/(ex||1);
   if(under){const n=Math.hypot(ex,ey)||1;best={nx:ey/n,ny:-ex/n,k:R+d};break}
   if(d<R&&(!best||R-d>best.k))best={nx:dx/(d||1),ny:dy/(d||1),k:R-d}}
  if(best){x+=best.nx*best.k;y+=best.ny*best.k;const v=vx*best.nx+vy*best.ny;ground=true;
   if(v<0){const e=v<-120?1.5:1;if(v<-520&&!held)L.forEach(l=>{l.vy+=Math.max(-420,v*.3)*(.5+Math.random()*.5);l.va+=(Math.random()-.5)*3});vx-=e*v*best.nx;vy-=e*v*best.ny}}
  /* rolls with the ground, but the face always comes back upright */
  va+=((ground?vx/R:va)-va)*Math.min(1,h*14);const slow=Math.max(0,1-Math.abs(vx)/260);a+=va*h;
  if(slow&&!held||held){const t=Math.round(a/6.2832)*6.2832;va+=(t-a)*60*h*(held?1:slow);va-=va*7*h*(held?1:slow)}
  for(const l of L){l.vx+=(-l.x*240-l.vx*6)*h;l.vy+=(-l.y*240-l.vy*6)*h;l.va+=(-l.a*210-l.va*5.5)*h;l.x+=l.vx*h;l.y+=l.vy*h;l.a+=l.va*h}};
 const paint=()=>{me.style.transform=`translate(${(x-R).toFixed(1)}px,${(y-R).toFixed(1)}px) rotate(${a.toFixed(3)}rad)`;
  for(const l of L){const move=Math.abs(l.x)+Math.abs(l.y)+Math.abs(l.a)*40+Math.abs(l.vx)*.02+Math.abs(l.vy)*.02>.15;if(move||l.moved)l.el.style.transform=move?`translate(${l.x.toFixed(1)}px,${l.y.toFixed(1)}px) rotate(${l.a.toFixed(3)}rad)`:'';l.moved=move}};
 const loop=t=>{left=Math.min(.05,left+(t-last)/1000);last=t;while(left>=1/240){step(1/240);left-=1/240}paint();
  const tilt=Math.abs(a-Math.round(a/6.2832)*6.2832);calm=!held&&ground&&Math.hypot(vx,vy)<26&&tilt<.02&&!L.some(l=>l.moved)?calm+1:0;
  if(calm>20){on=0;a=0;vx=vy=va=0;paint()}else requestAnimationFrame(loop)};
 const wake=()=>{calm=0;if(!on){on=1;last=performance.now();left=0;requestAnimationFrame(loop)}};
 const spot=e=>{const b=hero.getBoundingClientRect();return{x:Math.max(R,Math.min(W-R,e.clientX-b.left)),y:Math.max(R,Math.min(b.height-R,e.clientY-b.top))}};
 me.addEventListener('pointerdown',e=>{if(e.button)return;e.preventDefault();me.setPointerCapture(e.pointerId);const p=spot(e);held={x,y,dx:x-p.x,dy:y-p.y,px:e.clientX,py:e.clientY,far:0};me.classList.add('held');wake()});
 me.addEventListener('pointermove',e=>{e.stopPropagation();if(!held)return;const p=spot(e);held.x=p.x+held.dx;held.y=p.y+held.dy;held.far=Math.max(held.far,Math.hypot(e.clientX-held.px,e.clientY-held.py))});
 const drop=()=>{if(!held)return;const tap=held.far<6;held=null;me.classList.remove('held');inside=false;if(tap){vy=-1150;vx=(x>W/2?-1:1)*420}else{vx=cap(vx,2200);vy=cap(vy,2200)}wake()};
 me.addEventListener('pointerup',drop);me.addEventListener('pointercancel',drop);
 ball={fit};fit();me.classList.add('ball');x=W*.6;y=-R*2;me.style.transform=`translate(${x}px,${-R*4}px)`;
 setTimeout(()=>{h1.classList.add('loose');fit();x=Math.min(W-R,L[8].r+R*.1);y=-R;vx=-150;vy=500;live=true;wake()},1500);
}
}
}
