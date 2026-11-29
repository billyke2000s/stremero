"""Stream transitions built by scripts/build-transitions.py.

Each entry recreates the motion and timing of a well-known movie or game
transition style. They are style-only: no logos, characters, game art or
copyrighted sound. Every sound is synthesised in scripts/build-transitions.py.

Fields
  slug, name, category ('Movies' / 'Games' / 'And the rest'), blurb (card line),
  description (preview page), duration and cut (ms), still (ms shown before Play),
  sound (recipe name in build-transitions.py), setup (JS run once), draw (JS body of
  paint(c, w, h, ms)). The screen must be fully covered at `cut` and clear at the ends.

Helpers available to setup/draw: clamp, lerp, ease, easeIn, easeOut, easeInOut,
phase(ms, a, b), seeded(seed), rand (seeded per transition), layer(paint) -> cached
full-size canvas, DURATION, CUT.
"""

TRANSITIONS = [
# ---------------------------------------------------------------- Movies
dict(slug='galaxy-wipe', name='Galaxy wipe', category='Movies', duration=1600, cut=800, still=330,
     blurb='Space-opera soft edge wipe', sound='galaxy',
     description='The classic space-opera soft-edged wipe: a starfield sweeps across the screen, then wipes off the other side.',
     setup=r"""
const stars=[...Array(280)].map(()=>[rand(),rand(),rand()]);
const space=layer((g,w,h)=>{const gr=g.createLinearGradient(0,0,w,h);gr.addColorStop(0,'#04050d');gr.addColorStop(.55,'#0a0f2c');gr.addColorStop(1,'#170a2a');g.fillStyle=gr;g.fillRect(0,0,w,h);
 const neb=g.createRadialGradient(w*.7,h*.35,0,w*.7,h*.35,h*.8);neb.addColorStop(0,'rgba(90,120,255,.28)');neb.addColorStop(1,'rgba(90,120,255,0)');g.fillStyle=neb;g.fillRect(0,0,w,h);
 for(const[x,y,s]of stars){g.globalAlpha=.35+s*.65;g.fillStyle=s>.93?'#cfe0ff':'#fff';g.beginPath();g.arc(x*w,y*h,(.4+s*s*1.8)*h/700,0,7);g.fill()}g.globalAlpha=1});
function keep(c,w,h,x,soft,left){const g=c.createLinearGradient(x-soft,0,x+soft,0);g.addColorStop(0,left?'#000':'rgba(0,0,0,0)');g.addColorStop(1,left?'rgba(0,0,0,0)':'#000');c.globalCompositeOperation='destination-in';c.fillStyle=g;c.fillRect(0,0,w,h);c.globalCompositeOperation='source-over'}
""", draw=r"""
const soft=w*.035;c.drawImage(space(),0,0,w,h);
if(ms<CUT)keep(c,w,h,-soft+easeInOut(phase(ms,0,CUT-120))*(w+2*soft),soft,true);
else keep(c,w,h,-soft+easeInOut(phase(ms,CUT+120,DURATION))*(w+2*soft),soft,false);
"""),

dict(slug='clock-wipe', name='Clock wipe', category='Movies', duration=1800, cut=900, still=560,
     blurb='Space-opera radial clock sweep', sound='clock',
     description='A radial clock-hand sweep from twelve o’clock covers the screen, then a second sweep clears it.',
     setup=r"""
const art=layer((g,w,h)=>{const gr=g.createRadialGradient(w/2,h/2,0,w/2,h/2,Math.hypot(w,h)/2);gr.addColorStop(0,'#2b1442');gr.addColorStop(.6,'#0d0a24');gr.addColorStop(1,'#03030a');g.fillStyle=gr;g.fillRect(0,0,w,h);const r=seeded(7);for(let i=0;i<240;i++){const s=r();g.globalAlpha=.3+s*.7;g.fillStyle='#fff';g.beginPath();g.arc(r()*w,r()*h,(.5+s*s*1.6)*h/700,0,7);g.fill()}g.globalAlpha=1});
""", draw=r"""
const cx=w/2,cy=h/2,R=Math.hypot(w,h),top=-Math.PI/2,TAU=Math.PI*2;let a0,a1;
if(ms<CUT){a0=top;a1=top+easeInOut(phase(ms,0,CUT-100))*TAU}else{a0=top+easeInOut(phase(ms,CUT+100,DURATION))*TAU;a1=top+TAU}
const span=a1-a0;if(span<=1e-4)return;
c.save();c.beginPath();if(span>=TAU-1e-6)c.rect(0,0,w,h);else{c.moveTo(cx,cy);c.arc(cx,cy,R,a0,a1);c.closePath()}c.clip();c.drawImage(art(),0,0,w,h);c.restore();
if(span<TAU-1e-3){const a=ms<CUT?a1:a0;c.strokeStyle='rgba(200,215,255,.9)';c.lineWidth=Math.max(2,h/360);c.shadowColor='#9fb6ff';c.shadowBlur=h/50;c.beginPath();c.moveTo(cx,cy);c.lineTo(cx+Math.cos(a)*R,cy+Math.sin(a)*R);c.stroke()}
"""),

dict(slug='cartoon-iris', name='Cartoon iris', category='Movies', duration=2000, cut=1000, still=330,
     blurb='Golden-age cartoon iris out', sound='iris',
     description='The old cartoon sign-off: a black iris closes in, holds on a small circle, snaps shut, then opens again.',
     setup='', draw=r"""
const cx=w/2,cy=h/2,maxR=Math.hypot(w,h)/2+4,small=Math.min(w,h)*.11;
const f=t=>t<600?lerp(maxR,small,easeOut(t/600)):t<780?small:lerp(small,0,easeIn(phase(t,780,880)));
const r=f(ms<CUT?ms:DURATION-ms);
c.fillStyle='#000';c.beginPath();c.rect(0,0,w,h);if(r>.5){c.moveTo(cx+r,cy);c.arc(cx,cy,r,0,Math.PI*2,true)}c.fill('evenodd');
"""),

dict(slug='film-leader', name='Film leader', category='Movies', duration=2900, cut=1450, still=1300,
     blurb='3-2-1 projector countdown', sound='leader',
     description='An old projector countdown leader: sweeping hand, crosshair rings, flicker, dust and scratches counting 3, 2, 1.',
     setup=r"""
const grain=layer(g=>{const s=256;g.canvas.width=s;g.canvas.height=s;const d=g.createImageData(s,s),r=seeded(3);for(let i=0;i<d.data.length;i+=4){const v=r()*255;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=255}g.putImageData(d,0,0)});
""", draw=r"""
const alpha=Math.min(phase(ms,0,140),1-phase(ms,DURATION-150,DURATION));
const seg=Math.max(0,Math.min(2,Math.floor((ms-100)/900))),num=3-seg,local=clamp((ms-100-seg*900)/900);
const r=seeded(Math.floor(ms/41.7)+11),fl=.9+r()*.12,cx=w/2,cy=h/2,m=Math.min(w,h);
c.globalAlpha=alpha;c.fillStyle=`rgb(${150*fl|0},${147*fl|0},${138*fl|0})`;c.fillRect(0,0,w,h);
c.fillStyle='rgba(35,33,30,.5)';c.beginPath();c.moveTo(cx,cy);c.arc(cx,cy,Math.hypot(w,h),-Math.PI/2,-Math.PI/2+local*Math.PI*2);c.closePath();c.fill();
c.strokeStyle='rgba(20,20,18,.85)';c.lineWidth=Math.max(2,m/220);c.beginPath();c.moveTo(0,cy);c.lineTo(w,cy);c.moveTo(cx,0);c.lineTo(cx,h);c.stroke();
c.strokeStyle='#f3f1e8';c.lineWidth=Math.max(3,m/130);for(const k of[.36,.43]){c.beginPath();c.arc(cx,cy,m*k,0,Math.PI*2);c.stroke()}
c.fillStyle='#141412';c.font=`700 ${m*.5|0}px Georgia,"Times New Roman",serif`;c.textAlign='center';c.textBaseline='middle';c.fillText(String(num),cx,cy+m*.035);
c.save();c.translate(-r()*256,-r()*256);c.globalAlpha=alpha*.13;c.fillStyle=c.createPattern(grain(),'repeat');c.fillRect(0,0,w+256,h+256);c.restore();
c.globalAlpha=alpha*.6;for(let i=0,n=Math.floor(r()*3);i<n;i++){c.fillStyle=r()<.5?'#fff':'#111';c.fillRect(r()*w,0,Math.max(1,m/700),h)}
c.fillStyle='#111';for(let i=0;i<7;i++){c.beginPath();c.arc(r()*w,r()*h,r()*m/260+1,0,7);c.fill()}
c.globalAlpha=alpha;const v=c.createRadialGradient(cx,cy,m*.3,cx,cy,Math.hypot(w,h)/2);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=v;c.fillRect(0,0,w,h);
"""),

dict(slug='digital-rain', name='Digital rain', category='Movies', duration=2100, cut=1050, still=640,
     blurb='Falling green code', sound='rain',
     description='Columns of glowing green code rain down to fill the screen, then drain away top to bottom.',
     setup=r"""
const GL='01<>/\\|=+*#%$&@ΞΣΠΦΨΩ:;[]{}7495'.split('');
const cols=[...Array(240)].map(()=>[rand()*260,rand()*260]);
""", draw=r"""
const s=Math.max(12,h/34),n=Math.ceil(w/s),rows=Math.ceil(h/s)+1,tick=Math.floor(ms/70);
c.font=`700 ${s*.9|0}px ui-monospace,Consolas,"Courier New",monospace`;c.textAlign='center';c.textBaseline='top';
for(let i=0;i<n;i++){const[d1,d2]=cols[i%cols.length];let y0,y1;
 if(ms<CUT){y0=0;y1=easeIn(phase(ms,d1,d1+560))*(h+s)}else{y0=easeIn(phase(ms,CUT+90+d2,CUT+90+d2+560))*(h+s);y1=h+s}
 if(y1<=y0)continue;const x=i*s;c.fillStyle='#010d05';c.fillRect(x-.5,y0,s+1,y1-y0);
 for(let j=Math.max(0,Math.floor(y0/s));j<Math.ceil(y1/s)&&j<rows;j++){const y=j*s,hs=(Math.imul(i*73856093^j*19349663^(tick+(i*7+j*3)%5)*83492791,1)>>>0);if(hs%7===0)continue;
  const b=clamp(1-(ms<CUT?y1-y:y-y0)/(h*.6));c.fillStyle=b>.94?'#e6ffe9':`rgba(40,255,110,${.25+.75*b})`;c.fillText(GL[hs%GL.length],x+s/2,y)}}
"""),

dict(slug='star-wipe', name='Star wipe', category='Movies', duration=1600, cut=800, still=560,
     blurb='Retro TV sparkle star', sound='star',
     description='The cheesy retro TV star wipe: a sparkling star grows to fill the screen, then a star-shaped hole opens it back up.',
     setup=r"""
function starPath(p,cx,cy,R,rot){for(let k=0;k<10;k++){const a=rot-Math.PI/2+k*Math.PI/5,rr=k%2?R*.45:R,x=cx+Math.cos(a)*rr,y=cy+Math.sin(a)*rr;k?p.lineTo(x,y):p.moveTo(x,y)}p.closePath()}
const art=layer((g,w,h)=>{const gr=g.createLinearGradient(0,0,w,h);gr.addColorStop(0,'#ff4fd8');gr.addColorStop(.5,'#7b2cff');gr.addColorStop(1,'#ffcf3f');g.fillStyle=gr;g.fillRect(0,0,w,h);const r=seeded(5);
 for(let i=0;i<90;i++){g.globalAlpha=.25+r()*.6;g.fillStyle='#fff';const x=r()*w,y=r()*h,s=(2+r()*7)*h/1080;g.beginPath();g.moveTo(x,y-s*3);g.lineTo(x+s*.7,y);g.lineTo(x,y+s*3);g.lineTo(x-s*.7,y);g.closePath();g.moveTo(x-s*3,y);g.lineTo(x,y+s*.7);g.lineTo(x+s*3,y);g.lineTo(x,y-s*.7);g.closePath();g.fill()}g.globalAlpha=1});
""", draw=r"""
const cx=w/2,cy=h/2,full=Math.hypot(w,h)/2/.45*1.04,rot=ms/DURATION*Math.PI*.6,hole=ms>=CUT;
const R=hole?full*easeIn(phase(ms,CUT+90,DURATION)):full*easeInOut(phase(ms,0,CUT-90));
c.save();c.beginPath();if(hole)c.rect(0,0,w,h);if(R>.5)starPath(c,cx,cy,R,rot);c.clip('evenodd');c.drawImage(art(),0,0,w,h);c.restore();
if(R>.5&&R<full*.999){c.beginPath();starPath(c,cx,cy,R,rot);c.strokeStyle='#fff6c8';c.lineWidth=Math.max(3,h/150);c.shadowColor='#ffd84a';c.shadowBlur=h/40;c.stroke()}
"""),

dict(slug='vhs-rewind', name='VHS rewind', category='Movies', duration=1900, cut=950, still=700,
     blurb='Tape tracking, blue screen, REW', sound='vhs',
     description='A home-video tape cut: jittery tracking strips roll in to a blue screen reading REW, then PLAY as it rolls away.',
     setup=r"""
const snow=layer(g=>{g.canvas.width=320;g.canvas.height=180;const d=g.createImageData(320,180),r=seeded(9);for(let i=0;i<d.data.length;i+=4){const v=r()*255;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=255}g.putImageData(d,0,0)});
const strips=[...Array(28)].map(()=>[rand()*420,1450+rand()*380]);
""", draw=r"""
const n=strips.length,sh=h/n,r=seeded(Math.floor(ms/33)*7+1),full=ms>440&&ms<1450,sn=snow(),m=h/1080;
c.imageSmoothingEnabled=false;
for(let i=0;i<n;i++){const[a,b]=strips[i];if(ms<a||ms>b)continue;const y=i*sh,jx=full?(r()<.12?(r()-.5)*w*.02:0):(r()-.5)*w*.08;
 c.save();c.beginPath();c.rect(0,y-.5,w,sh+1);c.clip();c.translate(jx,0);c.fillStyle='#1238c4';c.fillRect(-w,y-1,w*3,sh+2);
 c.globalAlpha=full?.16:.55;c.drawImage(sn,r()*160|0,r()*90|0,160,90,-w*.1,0,w*1.2,h);c.restore()}
if(full){const by=h-(ms*.9*m)%(h*1.3);c.globalAlpha=.3;c.drawImage(sn,r()*160|0,r()*90|0,160,20,0,by,w,70*m);c.globalAlpha=1}
const osd=Math.min(phase(ms,420,470),1-phase(ms,1420,1460));
if(osd>0){c.globalAlpha=osd;c.font=`700 ${64*m|0}px "VCR OSD Mono",ui-monospace,Consolas,monospace`;c.textBaseline='top';c.textAlign='left';c.fillStyle='#fff';c.shadowColor='rgba(0,0,0,.6)';c.shadowOffsetX=c.shadowOffsetY=4*m;
 const rew=ms<CUT+150;c.fillText(rew?'◀◀ REW':'▶ PLAY',90*m,80*m);const sec=rew?Math.max(0,59-Math.floor(ms/16)):0,tc='SP 0:00:'+String(sec).padStart(2,'0');c.fillText(tc,w-90*m-c.measureText(tc).width,h-140*m)}
"""),

dict(slug='film-burn', name='Film burn', category='Movies', duration=1900, cut=950, still=420,
     blurb='Overheated reel burns through', sound='burn',
     description='The projector stalls and the frame burns: white-hot blooms swallow the screen, then burn holes eat it away.',
     setup=r"""
const blobs=[[0,0],[1,0],[0,1],[1,1],[.5,0],[.5,1],[0,.5],[1,.5]].map(([x,y])=>[x,y,rand()*180]);
const holes=[...Array(7)].map(()=>[.15+rand()*.7,.15+rand()*.7,rand()*220]);
function hot(c,x,y,r){const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,'rgba(255,250,225,1)');g.addColorStop(.35,'rgba(255,200,90,1)');g.addColorStop(.7,'rgba(230,80,20,.9)');g.addColorStop(1,'rgba(120,20,0,0)');c.fillStyle=g;c.fillRect(x-r,y-r,r*2,r*2)}
""", draw=r"""
const D2=Math.hypot(w,h),fl=.92+.08*Math.sin(ms*.09)*Math.sin(ms*.031);
if(ms<CUT){for(const[x,y,d]of blobs){const t=easeIn(phase(ms,d,d+620));if(t>0)hot(c,x*w,y*h,t*D2*1.1)}
 const f=phase(ms,560,CUT-60);if(f>0){c.globalAlpha=f;const g=c.createRadialGradient(w/2,h/2,0,w/2,h/2,D2*.6);g.addColorStop(0,'#fffbe8');g.addColorStop(1,'#ff9d3a');c.fillStyle=g;c.fillRect(0,0,w,h);c.globalAlpha=1}}
else{const g=c.createRadialGradient(w/2,h/2,0,w/2,h/2,D2*.6);g.addColorStop(0,'#fffbe8');g.addColorStop(1,'#ff9d3a');c.fillStyle=g;c.fillRect(0,0,w,h);
 const rs=holes.map(([x,y,d])=>[x*w,y*h,easeIn(phase(ms,CUT+80+d,CUT+80+d+650))*D2*1.1]).filter(v=>v[2]>0);
 for(const[x,y,r]of rs){const rim=c.createRadialGradient(x,y,r*.7,x,y,r*1.25);rim.addColorStop(0,'rgba(90,12,0,1)');rim.addColorStop(.5,'rgba(255,110,20,1)');rim.addColorStop(1,'rgba(255,200,90,0)');c.fillStyle=rim;c.fillRect(0,0,w,h)}
 c.globalCompositeOperation='destination-out';for(const[x,y,r]of rs){c.beginPath();c.arc(x,y,r*.8,0,7);c.fill()}c.globalCompositeOperation='source-over'}
c.globalAlpha=1;c.globalCompositeOperation='source-atop';c.fillStyle=`rgba(90,25,0,${(1-fl)*2.2})`;c.fillRect(0,0,w,h);c.globalCompositeOperation='source-over';
"""),

dict(slug='anime-speed-lines', name='Anime speed lines', category='Movies', duration=1400, cut=700, still=430,
     blurb='Focus lines rush the frame', sound='speed',
     description='Manga-style focus lines rush in from the edges until the frame goes white, then burst back out.',
     setup=r"""
const lines=[...Array(170)].map(()=>[rand()*Math.PI*2,.3+rand()*.7,.004+rand()*.012]);
""", draw=r"""
const cx=w/2,cy=h/2,D2=Math.hypot(w,h)/2+10;
const hole=ms<CUT?D2*(1-easeOut(phase(ms,0,CUT-120))):D2*easeIn(phase(ms,CUT+120,DURATION));
c.fillStyle='#fff';c.beginPath();c.rect(0,0,w,h);if(hole>.5){c.moveTo(cx+hole,cy);c.arc(cx,cy,hole,0,Math.PI*2,true)}c.fill('evenodd');
const r=seeded(Math.floor(ms/50)+3);c.fillStyle='#0b0b0e';
for(const[a0,len,wd]of lines){const a=a0+(r()-.5)*.03,inner=Math.max(hole,D2*(1-len)*.9+r()*D2*.05),outer=D2*1.5;if(inner>=D2)continue;
 c.beginPath();c.moveTo(cx+Math.cos(a)*inner,cy+Math.sin(a)*inner);c.lineTo(cx+Math.cos(a-wd)*outer,cy+Math.sin(a-wd)*outer);c.lineTo(cx+Math.cos(a+wd)*outer,cy+Math.sin(a+wd)*outer);c.closePath();c.fill()}
"""),

# ---------------------------------------------------------------- Games
dict(slug='wild-encounter', name='Wild encounter', category='Games', duration=1900, cut=950, still=640,
     blurb='Handheld RPG battle start', sound='encounter',
     description='The handheld monster-RPG battle start: two white flashes, a black pinwheel closing in, then bars sliding away.',
     setup='', draw=r"""
const cx=w/2,cy=h/2,R=Math.hypot(w,h);c.fillStyle='#050508';
if(ms<CUT){const q=easeInOut(phase(ms,330,860));
 if(q>=1)c.fillRect(0,0,w,h);else if(q>0){const k=12,spin=q*Math.PI*.9;c.beginPath();for(let i=0;i<k;i++){const a=i*Math.PI*2/k+spin;c.moveTo(cx,cy);c.arc(cx,cy,R,a,a+q*Math.PI*2/k*1.002);c.closePath()}c.fill()}
 if(ms<340){c.globalAlpha=.85*Math.abs(Math.sin(ms/170*Math.PI));c.fillStyle='#fff';c.fillRect(0,0,w,h)}}
else{const n=12,bh=h/n;for(let i=0;i<n;i++){const t=easeIn(phase(ms,CUT+60+i*28,CUT+580+i*28));c.fillRect((i%2?1:-1)*t*w,i*bh-.5,w,bh+1)}}
"""),

dict(slug='battle-shatter', name='Battle shatter', category='Games', duration=2100, cut=900, still=760,
     blurb='JRPG swirl and glass shatter', sound='shatter',
     description='The classic JRPG battle start: a flash, a blue vortex, cracks spreading out, then the pane shatters toward you.',
     setup=r"""
const GX=9,GY=6,pts=[];for(let j=0;j<=GY;j++)for(let i=0;i<=GX;i++){let x=i/GX,y=j/GY;if(i>0&&i<GX)x+=(rand()-.5)*.6/GX;if(j>0&&j<GY)y+=(rand()-.5)*.6/GY;pts.push([x,y])}
const P=(i,j)=>pts[j*(GX+1)+i],tris=[];
for(let j=0;j<GY;j++)for(let i=0;i<GX;i++){const a=P(i,j),b=P(i+1,j),d=P(i+1,j+1),e=P(i,j+1);for(const t of rand()<.5?[[a,b,d],[a,d,e]]:[[a,b,e],[b,d,e]]){const cx=(t[0][0]+t[1][0]+t[2][0])/3,cy=(t[0][1]+t[1][1]+t[2][1])/3;tris.push({t,cx,cy,spin:(rand()-.5)*6,delay:Math.hypot(cx-.5,cy-.5)*260+rand()*80,z:.6+rand()*.8})}}
const swirl=layer((g,w,h)=>{const D=Math.hypot(w,h)/2,gr=g.createRadialGradient(w/2,h/2,0,w/2,h/2,D);gr.addColorStop(0,'#3d5cff');gr.addColorStop(.45,'#14205e');gr.addColorStop(1,'#03040c');g.fillStyle=gr;g.fillRect(0,0,w,h);
 g.globalCompositeOperation='lighter';g.lineWidth=h/40;for(let i=0;i<14;i++){g.strokeStyle=`rgba(120,160,255,${.05+i*.006})`;g.beginPath();for(let a=0;a<Math.PI*6;a+=.05){const rr=a/(Math.PI*6)*D,x=w/2+Math.cos(a+i*.45)*rr,y=h/2+Math.sin(a+i*.45)*rr;a?g.lineTo(x,y):g.moveTo(x,y)}g.stroke()}g.globalCompositeOperation='source-over'});
function tri(c,s,w,h){c.beginPath();c.moveTo(s.t[0][0]*w,s.t[0][1]*h);c.lineTo(s.t[1][0]*w,s.t[1][1]*h);c.lineTo(s.t[2][0]*w,s.t[2][1]*h);c.closePath()}
function cracks(c,w,h,reach){c.strokeStyle='rgba(225,238,255,.75)';c.lineWidth=Math.max(1,h/600);for(const s of tris)if(Math.hypot(s.cx-.5,s.cy-.5)<reach){tri(c,s,w,h);c.stroke()}}
""", draw=r"""
const sw=swirl();
if(ms<CUT){const a=easeInOut(phase(ms,120,620));
 if(a>0){c.save();c.globalAlpha=a;c.translate(w/2,h/2);c.rotate((1-a)*1.2);c.scale(1+(1-a)*.6,1+(1-a)*.6);c.translate(-w/2,-h/2);c.drawImage(sw,0,0,w,h);c.restore()}
 const reach=easeOut(phase(ms,640,860))*.8;if(reach>0)cracks(c,w,h,reach);
 const f=Math.max(0,1-Math.abs(ms-120)/120);if(f>0){c.globalAlpha=f*.9;c.fillStyle='#fff';c.fillRect(0,0,w,h)}}
else if(ms<CUT+60){c.drawImage(sw,0,0,w,h);cracks(c,w,h,1)}
else for(const s of tris){const t=easeIn(phase(ms,CUT+60+s.delay,CUT+860+s.delay));if(t>=1)continue;const k=1+t*1.8*s.z,sc=1+t*.5*s.z;
 c.save();c.globalAlpha=1-t*t;c.translate(w/2+(s.cx-.5)*w*k,h/2+(s.cy-.5)*h*k+t*t*h*.4);c.rotate(s.spin*t);c.scale(sc,sc);c.translate(-s.cx*w,-s.cy*h);
 tri(c,s,w,h);c.save();c.clip();c.drawImage(sw,0,0,w,h);c.restore();c.strokeStyle='rgba(220,235,255,.85)';c.lineWidth=Math.max(1,h/700);c.stroke();c.restore()}
"""),

dict(slug='8-bit-mosaic', name='8-bit mosaic', category='Games', duration=1700, cut=850, still=620,
     blurb='Retro console block dissolve', sound='mosaic',
     description='A retro console screen change: chunky blocks dither in through four palette steps, then clear in a diagonal sweep.',
     setup=r"""
const BAYER=[0,32,8,40,2,34,10,42,48,16,56,24,50,18,58,26,12,44,4,36,14,46,6,38,60,28,52,20,62,30,54,22,3,35,11,43,1,33,9,41,51,19,59,27,49,17,57,25,15,47,7,39,13,45,5,37,63,31,55,23,61,29,53,21];
const PAL=['#bcf0fc','#3cbcfc','#0058f8','#1c1898','#0b0b2a'];
""", draw=r"""
const s=Math.ceil(h/12),cols=Math.ceil(w/s),rows=Math.ceil(h/s);
for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){const b=BAYER[(j%8)*8+i%8]/64;let step;
 if(ms<CUT){const age=(phase(ms,0,CUT-110)-b*.8)/.2;if(age<=0)continue;step=Math.min(4,Math.floor(age*4))}
 else{const o=(i+j)/(cols+rows)*.75+b*.05,age=(phase(ms,CUT+110,DURATION)-o)/.2;if(age>=1)continue;step=age<=0?4:Math.max(0,3-Math.floor(age*4))}
 c.fillStyle=PAL[step];c.fillRect(i*s,j*s,s,s)}
"""),

dict(slug='boss-warning', name='Boss warning', category='Games', duration=2300, cut=1150, still=900,
     blurb='Arcade shooter hazard alarm', sound='boss',
     description='The arcade shooter boss alarm: hazard-striped shutters slam shut and WARNING flashes before they part again.',
     setup=r"""
function stripes(c,w,y,hh,m,ms,dir){c.save();c.beginPath();c.rect(0,y,w,hh);c.clip();c.fillStyle='#ffc400';c.fillRect(0,y,w,hh);c.fillStyle='#111';const p=70*m,off=(ms*.25*m*dir)%(p*2);
 for(let x=-p*4+off-hh;x<w+hh;x+=p*2){c.beginPath();c.moveTo(x,y+hh);c.lineTo(x+p,y+hh);c.lineTo(x+p+hh,y);c.lineTo(x+hh,y);c.closePath();c.fill()}c.restore()}
""", draw=r"""
const m=h/1080,k=ms<CUT?easeOut(phase(ms,0,480)):1-easeIn(phase(ms,1750,2250));if(k<=0)return;
const ph=h/2*k+1,pulse=.5+.5*Math.sin(ms/90);
for(const top of[true,false]){c.save();c.beginPath();top?c.rect(0,0,w,ph):c.rect(0,h-ph,w,ph);c.clip();
 const g=c.createLinearGradient(0,top?0:h,0,top?ph:h-ph);g.addColorStop(0,'#160103');g.addColorStop(1,`rgb(${70+60*pulse|0},4,10)`);c.fillStyle=g;c.fillRect(0,0,w,h);
 const edge=top?ph:h-ph;c.fillStyle='#070001';c.fillRect(0,top?edge-110*m:edge,w,110*m);stripes(c,w,top?edge-170*m:edge+110*m,60*m,m,ms,top?1:-1);c.restore()}
if(k>=1){const on=Math.floor(ms/180)%2;c.font=`900 ${150*m|0}px Impact,"Arial Black",sans-serif`;c.textAlign='center';c.textBaseline='middle';c.fillStyle=on?'#ff1a2a':'#6a000c';c.shadowColor='#ff0020';c.shadowBlur=on?40*m:0;c.fillText('WARNING',w/2,h/2+6*m)}
"""),

dict(slug='versus-slash', name='Versus slash', category='Games', duration=1700, cut=850, still=700,
     blurb='Fighting game VS slam', sound='versus',
     description='The fighting game versus screen: a blade slash, two panels slamming together on a diagonal, flash, shake and VS.',
     setup=r"""
function half(c,w,h,dx,left){const sx0=w*.6,sx1=w*.4,X=y=>sx0+(sx1-sx0)*y/h,ov=3,far=left?-w:w*2;
 c.beginPath();c.moveTo(far+dx,-80);c.lineTo(X(-80)+(left?ov:-ov)+dx,-80);c.lineTo(X(h+80)+(left?ov:-ov)+dx,h+80);c.lineTo(far+dx,h+80);c.closePath()}
""", draw=r"""
const m=h/1080,sh=ms>520&&ms<760?Math.sin((ms-520)/18)*(1-(ms-520)/240)*h*.012:0;
const dl=ms<CUT?-(1-easeIn(phase(ms,200,520)))*w*1.3:-easeIn(phase(ms,1100,1550))*w*1.3;
c.save();c.translate(sh,sh*.4);
let g=c.createLinearGradient(0,0,w*.6,h);g.addColorStop(0,'#ff2a3d');g.addColorStop(1,'#7d0816');half(c,w,h,dl,true);c.fillStyle=g;c.fill();
g=c.createLinearGradient(w,0,w*.4,h);g.addColorStop(0,'#1c2440');g.addColorStop(1,'#04050a');half(c,w,h,-dl,false);c.fillStyle=g;c.fill();
if(ms>=520&&ms<1100){const p=easeOut(phase(ms,520,640)),a=1-phase(ms,1040,1100);c.globalAlpha=a;c.font=`italic 900 ${260*m*(1.6-.6*p)|0}px Impact,"Arial Black",sans-serif`;c.textAlign='center';c.textBaseline='middle';
 c.lineWidth=14*m;c.strokeStyle='#000';c.strokeText('VS',w/2,h/2);c.fillStyle='#fff';c.fillText('VS',w/2,h/2);c.globalAlpha=1}
c.restore();
if(ms<300){const t=easeOut(ms/220),a=1-ms/300,x0=w*.6,x1=w*.4;c.globalAlpha=a;c.strokeStyle='#fff';c.shadowColor='#ffd9de';c.shadowBlur=20*m;c.lineWidth=8*m*(1-t*.5);c.beginPath();
 c.moveTo(w/2+(x0-w/2)*t*1.6,h/2-h*.8*t);c.lineTo(w/2+(x1-w/2)*t*1.6,h/2+h*.8*t);c.stroke();c.shadowBlur=0}
if(ms>=520&&ms<700){c.globalAlpha=1-(ms-520)/180;c.fillStyle='#fff';c.fillRect(0,0,w,h)}
"""),

dict(slug='phantom-cut-in', name='Phantom cut-in', category='Games', duration=1700, cut=850, still=640,
     blurb='Stylish red and black shards', sound='phantom',
     description='A stylish JRPG cut-in: jagged red, black and white shards slash across into a halftone burst, then rip away.',
     setup=r"""
const COLS=['#0a0a0a','#e5001c','#f4f4f4','#0a0a0a','#e5001c'],FINAL=[.72,.5,.3,.12,-.42];
const jag=COLS.map(()=>[...Array(10)].map(()=>(rand()-.5)));
const art=layer((g,w,h)=>{g.fillStyle='#e5001c';g.fillRect(0,0,w,h);const m=h/1080,s=26*m;
 for(let y=0;y<h+s;y+=s)for(let x=(y/s%2)*s/2;x<w+s;x+=s){const r=(x/w+y/h)*.5;g.fillStyle='rgba(0,0,0,.28)';g.beginPath();g.arc(x,y,s*.12+s*.3*r*r,0,7);g.fill()}
 g.fillStyle='#0a0a0a';g.beginPath();const r2=seeded(4);for(let k=0;k<26;k++){const a=k/26*Math.PI*2,rr=(k%2?.18:.52+r2()*.25)*h;g.lineTo(w*.62+Math.cos(a)*rr,h*.5+Math.sin(a)*rr)}g.closePath();g.fill();
 g.fillStyle='#f4f4f4';g.beginPath();g.moveTo(w*.05,h*.86);g.lineTo(w*.98,h*.18);g.lineTo(w*.93,h*.3);g.lineTo(w*.1,h*.94);g.closePath();g.fill()});
function band(c,w,h,i,L){const W=w*1.6,sk=w*.18,n=jag[i].length,J=w*.025;c.beginPath();
 for(let k=0;k<n;k++){const y=-40+(h+80)*k/(n-1);c.lineTo(L+sk*(1-k/(n-1))+jag[i][k]*J,y)}for(let k=n-1;k>=0;k--){const y=-40+(h+80)*k/(n-1);c.lineTo(L+W+sk*(1-k/(n-1))-jag[i][n-1-k]*J,y)}c.closePath()}
""", draw=r"""
for(let i=0;i<COLS.length;i++){let L;const fin=FINAL[i]*w,top=i===COLS.length-1;
 if(ms<CUT)L=lerp(w*1.25,fin,easeOut(phase(ms,i*70,i*70+380)));else{const d=(COLS.length-1-i)*60;L=fin-easeIn(phase(ms,CUT+100+d,CUT+520+d))*(fin+w*1.6+w*.25)}
 band(c,w,h,i,L);if(top){c.save();c.clip();c.drawImage(art(),L-fin,0,w,h);c.restore()}else{c.fillStyle=COLS[i];c.fill()}}
"""),

dict(slug='respawn-scan', name='Respawn scan', category='Games', duration=2000, cut=1000, still=900,
     blurb='Sci-fi shooter hex respawn', sound='respawn',
     description='A sci-fi shooter respawn: a scan line lays down a hex shield, a RESPAWNING bar fills, then the hexes blink out.',
     setup=r"""
const BASE='#06232b';
function hex(c,x,y,R){c.beginPath();for(let k=0;k<6;k++){const a=k*Math.PI/3;c.lineTo(x+Math.cos(a)*R,y+Math.sin(a)*R)}c.closePath()}
function grid(w,h,fn){const R=h/9,dx=R*1.5,dy=Math.sqrt(3)*R;for(let i=-1;i<w/dx+1;i++)for(let j=-1;j<h/dy+1;j++)fn(i*dx,j*dy+(i&1?dy/2:0),R,(Math.imul(i*92821^j*68917,2654435761)>>>0)/4294967296)}
""", draw=r"""
const m=h/1080;
if(ms<880){const R=h/9,ys=phase(ms,0,620)*(h+2*R)-R;
 grid(w,h,(x,y,R,hs)=>{if(y>ys)return;const age=clamp((ms-(y+R)/(h+2*R)*620)/250),v=1-age;
  hex(c,x,y,R);c.fillStyle=`rgb(${6+120*v|0},${35+210*v|0},${43+212*v|0})`;c.fill();c.strokeStyle=c.fillStyle;c.lineWidth=1.5;c.stroke()});
 if(ms<640){c.fillStyle='#bffaff';c.shadowColor='#3ff0ff';c.shadowBlur=30*m;c.fillRect(0,ys-3*m,w,6*m);c.shadowBlur=0}}
else if(ms<1140){c.fillStyle=BASE;c.fillRect(0,0,w,h)}
else grid(w,h,(x,y,R,hs)=>{const t=(phase(ms,1140,1880)-hs*.8)/.2;if(t>=1)return;hex(c,x,y,R);c.fillStyle=t>0?`rgb(${60+180*t|0},${160+95*t|0},255)`:BASE;c.fill();c.strokeStyle=c.fillStyle;c.lineWidth=1.5;c.stroke()});
if(ms>=600){c.save();c.globalAlpha=ms<1140?1:Math.max(0,1-(ms-1140)/300)*.9;c.strokeStyle='rgba(80,230,255,.22)';c.lineWidth=2*m;
 grid(w,h,(x,y,R)=>{if(ms>=1140){return}hex(c,x,y,R*.92);c.stroke()});
 const tx=Math.min(1,(ms-600)/150);c.globalAlpha*=tx;c.font=`700 ${44*m|0}px "Segoe UI",Arial,sans-serif`;c.textAlign='center';c.textBaseline='middle';c.fillStyle='#bdf7ff';c.shadowColor='#2ee6ff';c.shadowBlur=18*m;
 c.fillText('R E S P A W N I N G',w/2,h/2-40*m);c.shadowBlur=0;c.strokeStyle='#7ff1ff';c.lineWidth=3*m;c.strokeRect(w/2-300*m,h/2+10*m,600*m,26*m);
 c.fillStyle='#7ff1ff';c.fillRect(w/2-294*m,h/2+16*m,588*m*clamp((ms-650)/550),14*m);c.restore()}
"""),
]

# Hand-made transitions that live in site/_transitions/ but are not generated.
HANDMADE = [
dict(slug='bat-spin', name='Bat spin', category='Movies', duration=2100, cut=960, still=400,
     blurb='1966-inspired spin · original audio', audio='Original audio',
     description='A full-screen spinning backdrop with an independently zooming bat.'),
]
