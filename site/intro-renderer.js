/* A deterministic canvas timeline, shared by the editor and its offline exports. */
(function (root) {
  'use strict';
  function createIntroRuntime() {
    const DEFAULTS = Object.freeze({
      title: 'Obskyra', suffix: 'hub', subtitle: 'community', recText: 'REC',
      background: '#000000', text: '#ffffff', accent: '#ff9900', boxText: '#000000',
      subtitleColor: '#ffffff', iconColor: '#ff9900', font: 'original', weight: '700',
      fontSize: 150, subtitleSize: 64, subtitleSpacing: 0, boxPadding: 16, radius: 16,
      scale: 100, x: 50, y: 44, subtitleY: 64, lead: 1.64, reveal: 0.48, hold: 0.84,
      angle: 28, stroke: 12, showRec: true, showLaptop: true, showPlay: true,
      showDot: true, showSubtitle: true, loop: false, sound: true, volume: 80,
      audioOffset: 0, backgroundOpacity: 100, transparent: false, template: 'classic'
    });
    const limits = {fontSize:[40,300],subtitleSize:[16,150],subtitleSpacing:[-10,100],
      boxPadding:[0,80],radius:[0,100],scale:[25,180],x:[5,95],y:[10,85],subtitleY:[15,95],
      lead:[0,5],reveal:[0.1,3],hold:[0.1,20],angle:[-180,180],stroke:[1,30],
      volume:[0,100],audioOffset:[0,120],backgroundOpacity:[0,100]};
    const colorKeys = ['background','text','accent','boxText','subtitleColor','iconColor'];
    const fonts = {original:'"Stremero Original"', arial:'Arial', helvetica:'Helvetica, Arial',
      georgia:'Georgia', monospace:'monospace', custom:'"Stremero Custom"'};
    function templateDefaults(id) {
      const tpl = Object.hasOwn(TEMPLATES, id) ? id : 'classic';
      return {...DEFAULTS, ...TEMPLATES[tpl].defaults, template: tpl};
    }
    function normalize(value = {}) {
      if (!value || typeof value !== 'object') value = {};
      const s = templateDefaults(value.template);
      for (const key of ['title','suffix','subtitle','recText']) {
        if (typeof value[key] === 'string') s[key] = value[key].slice(0, key === 'recText' ? 20 : 80);
      }
      for (const key of colorKeys) if (/^#[0-9a-f]{6}$/i.test(value[key])) s[key] = value[key];
      for (const [key, [lo, hi]] of Object.entries(limits)) {
        const n = Number(value[key]);
        if (value[key] !== undefined && Number.isFinite(n)) s[key] = Math.max(lo, Math.min(hi, n));
      }
      for (const key of Object.keys(DEFAULTS).filter(k => typeof DEFAULTS[k] === 'boolean')) {
        if (typeof value[key] === 'boolean') s[key] = value[key];
      }
      if (s.template === 'orbital') s.hold = Math.max(4.8,s.hold);
      if (Object.hasOwn(fonts, value.font)) s.font = value.font;
      if (['400','700','900'].includes(value.weight)) s.weight = value.weight;
      return s;
    }
    const clamp = n => Math.max(0, Math.min(1, n));
    const ease = n => 1 - Math.pow(1-clamp(n), 3);
    const duration = s => s.lead + s.reveal + s.hold;
    function rounded(c, x, y, w, h, r) {
      r = Math.min(r, Math.abs(w)/2, Math.abs(h)/2);
      c.beginPath(); c.roundRect(x,y,w,h,r);
    }
    function triangle(c, x, y, r, angle = 0) {
      c.save(); c.translate(x,y); c.rotate(angle); c.beginPath();
      c.moveTo(-r*.6,-r); c.lineTo(r,0); c.lineTo(-r*.6,r); c.closePath(); c.fill(); c.restore();
    }
    function tracked(c, text, x, y, width, time, start, reveal, spacing) {
      const chars = Array.from(text);
      const sum = chars.reduce((n,ch) => n + c.measureText(ch).width, 0);
      const gap = chars.length > 1 ? (spacing || (width-sum)/(chars.length-1)) : 0;
      const lineWidth = Math.max(1,sum+Math.max(0,chars.length-1)*gap);
      const fit = Math.min(1,width/lineWidth);
      c.save();c.translate(x+(width-lineWidth*fit)/2,y);c.scale(fit,1);x=0;y=0;
      chars.forEach((ch,i) => {
        const cw = c.measureText(ch).width;
        const u = clamp((time-start-i/Math.max(1,chars.length)*reveal*.75)/(reveal*.25));
        if (u > 0) {
          c.save(); c.translate(x+cw/2,y+32*(1-u)); c.rotate(-Math.PI*.4*(1-u));
          c.globalAlpha *= u; c.fillText(ch,-cw/2,0); c.restore();
        }
        x += cw+gap;
      });
      c.restore();
    }
    /* ---------- Templates beyond Classic. Each is drawn from scratch every frame. ---------- */
    function rng(seed) {
      let a=(seed>>>0)||1;
      return () => {a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296;};
    }
    function rgb(hex) {const n=parseInt(hex.slice(1),16);return [n>>16&255,n>>8&255,n&255];}
    function rgba(hex,a) {const [r,g,b]=rgb(hex);return `rgba(${r},${g},${b},${Math.max(0,Math.min(1,a))})`;}
    function mix(h1,h2,k) {const a=rgb(h1),b=rgb(h2);return 'rgb('+a.map((v,i)=>Math.round(v+(b[i]-v)*k)).join(',')+')';}
    const backOut = n => {n=clamp(n);const k=1.7;return 1+(k+1)*Math.pow(n-1,3)+k*Math.pow(n-1,2);};
    function phases(s,t) {
      return {a:s.lead?clamp(t/s.lead):1,b:clamp((t-s.lead)/s.reveal),h:clamp((t-s.lead-s.reveal)/s.hold),r:t-s.lead};
    }
    // Title geometry shared by every template: centre, font and the scale that keeps it on screen.
    function titleBox(r,size) {
      const s=r.settings,c=r.ctx;size=size||s.fontSize;c.font=r.font(size);
      const w=Math.max(1,c.measureText(s.title).width);
      return {x:s.x*19.2,y:s.y*10.8,size,w,k:Math.min(s.scale/100,1700/w)};
    }
    // Calls fn(char, x) for each character, x measured from the centre of the line.
    function chars(c,text,fn) {
      const list=Array.from(text),w=c.measureText(text).width;
      list.forEach((ch,i)=>{const x=c.measureText(list.slice(0,i).join('')).width-w/2;fn(ch,x,i,list.length,c.measureText(ch).width);});
    }
    function subtitle(r,alpha,opts={}) {
      const s=r.settings,c=r.ctx;
      if(!s.showSubtitle||!s.subtitle||alpha<=0)return;
      c.save();c.globalAlpha*=clamp(alpha);c.fillStyle=opts.color||s.subtitleColor;
      c.font=(opts.italic?'italic ':'')+r.font(s.subtitleSize);c.textAlign='left';c.textBaseline='middle';
      const text=opts.upper?s.subtitle.toUpperCase():s.subtitle,list=Array.from(text);
      const sp=s.subtitleSpacing,raw=c.measureText(text).width+Math.max(0,list.length-1)*sp;
      const k=Math.min(1,1700/Math.max(1,raw));
      c.translate(s.x*19.2,s.subtitleY*10.8);if(opts.rotate)c.rotate(opts.rotate);c.scale(k*(opts.scale||1),k*(opts.scale||1));
      if(opts.glow){c.shadowColor=opts.glow;c.shadowBlur=opts.blur||24;}
      if(opts.stroke){c.save();c.shadowBlur=0;c.strokeStyle=opts.stroke;c.lineWidth=8;c.lineJoin='round';let sx=-raw/2;
        for(const ch of list){c.strokeText(ch,sx,0);sx+=c.measureText(ch).width+sp;}c.restore();}
      let x=-raw/2;
      list.forEach((ch,i)=>{const show=opts.reveal?opts.reveal(i,list.length):1;
        if(show>0){c.save();c.globalAlpha*=clamp(show);c.fillText(opts.swap?opts.swap(ch,i,list.length):ch,x,0);c.restore();}
        x+=c.measureText(ch).width+sp;});
      c.restore();
    }
    function vignette(c,strength=.75) {
      const g=c.createRadialGradient(960,540,300,960,540,1150);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,`rgba(0,0,0,${strength})`);
      c.fillStyle=g;c.fillRect(0,0,1920,1080);
    }
    function grain(c,seed,count,alpha) {
      const R=rng(seed);c.save();
      for(let i=0;i<count;i++){c.fillStyle=R()<.5?`rgba(255,255,255,${alpha*R()})`:`rgba(0,0,0,${alpha*R()})`;const z=1+R()*2.5;c.fillRect(R()*1920,R()*1080,z,z);}
      c.restore();
    }
    // Text sampled into blocks, cached per text and font (used by Pixel Start).
    function pixels(r,text,height) {
      const key=text+'|'+r.font(height);r.pixelCache=r.pixelCache||{};
      if(r.pixelCache[key])return r.pixelCache[key];
      const canvas=document.createElement('canvas'),c=canvas.getContext('2d');
      c.font=r.font(height);const w=Math.max(1,Math.ceil(c.measureText(text).width));
      canvas.width=Math.min(2000,w+4);canvas.height=Math.ceil(height*1.4);
      c.font=r.font(height);c.textBaseline='middle';c.fillStyle='#fff';c.fillText(text,2,canvas.height/2);
      const d=c.getImageData(0,0,canvas.width,canvas.height).data,list=[];
      for(let y=0;y<canvas.height;y++)for(let x=0;x<canvas.width;x++)if(d[(y*canvas.width+x)*4+3]>110)list.push([x-canvas.width/2,y-canvas.height/2]);
      const keys=Object.keys(r.pixelCache);if(keys.length>8)delete r.pixelCache[keys[0]];
      return r.pixelCache[key]={list,w:canvas.width,h:canvas.height};
    }
    const NEON_TITLE=[[0,.06],[.14,.2],[.32,.36],[.42,.7],[.78,99]],NEON_SUB=[[.6,.65],[.72,.75],[.9,99]];
    const lit=(table,x)=>table.some(([a,b])=>x>=a&&x<b);

    function orbitalAtmosphere() {
      const surface = document.createElement('canvas');
      surface.width = 960;
      surface.height = 540;
      const c = surface.getContext('2d');
      const random = rng(407);
      c.globalCompositeOperation = 'screen';
      for (let i = 0; i < 110; i++) {
        const x = random() * 1150 - 85;
        const y = 272 + (x - 480) * .16 + (random() - .5) * 205;
        const radius = 26 + random() * 145;
        const fog = c.createRadialGradient(x, y, 0, x, y, radius);
        fog.addColorStop(0, rgba(i % 5 ? '#285a9d' : '#675585', .035 + random() * .20));
        fog.addColorStop(.42, rgba('#214675', .045));
        fog.addColorStop(1, rgba('#214675', 0));
        c.fillStyle = fog;
        c.fillRect(x - radius, y - radius, radius * 2, radius * 2);
      }
      return surface;
    }

    const orbitalProgress = (value, start, end) => {
      const p = clamp((value - start) / (end - start));
      return p * p * (3 - 2 * p);
    };

    function orbitalTimeline(settings) {
      const end = duration(settings);
      return {countdown: end - 4.8, cue: end - 1.8, fade: end - .8, end};
    }

    function drawOrbital(r, c, t) {
      const s = r.settings;
      const box = titleBox(r);
      const {countdown, cue, fade, end} = orbitalTimeline(s);
      const since = t - s.lead;
      const opening = orbitalProgress(t, 0, 1.6);
      const buildup = (s.lead ? orbitalProgress(t, Math.min(.45,s.lead/2), s.lead) : 1);
      const aftermath = orbitalProgress(since, .15, 3.4);
      const closing = orbitalProgress(t, fade, end);
      const impact = since < 0 ? 0 : Math.exp(-since * 2.7);
      const cx = 960 - 125 * (1 - buildup);
      const cy = 535 + 29 * buildup + 28 * aftermath;
      const radius = 350 + 79 * buildup + 21 * aftermath;

      if (!r.orbitalScene) {
        const random = rng(24);
        const stars = Array.from({length: 230}, () => ({
          x: random() * 2180 - 130, y: random() * 1180 - 50,
          depth: .1 + random() * .9, size: .5 + random() ** 3 * 2.25,
          phase: random() * Math.PI * 2
        }));
        r.orbitalScene = {fog: orbitalAtmosphere(), stars};
      }
      const {fog, stars} = r.orbitalScene;
      c.drawImage(fog, -60 - t * 8, -75 - t * 2, 2090 + t * 16, 1240 + t * 4);

      c.save();
      c.translate(960, 540);
      for (const star of stars) {
        const x = star.x - 960, y = star.y - 540;
        const drift = 1 + t * star.depth * .013;
        const twinkle = .74 + .26 * Math.sin(t * 1.6 + star.phase);
        c.fillStyle = rgba('#c7ddff', twinkle * (.2 + star.depth * .53));
        c.fillRect(x * drift, y * drift, star.size, star.size);
      }
      c.restore();

      // The dark planet crosses in front of the light, leaving a lit edge.
      const lightX = cx + radius * .45;
      const lightY = cy - radius * .83;
      const haloSize = 180 + 300 * buildup;
      const halo = c.createRadialGradient(lightX, lightY, 1, lightX, lightY, haloSize);
      halo.addColorStop(0, rgba('#d8ecff', .62 + impact * .24));
      halo.addColorStop(.22, rgba('#518cf1', .41));
      halo.addColorStop(.6, rgba('#395dc0', .14));
      halo.addColorStop(1, rgba('#2850a0', 0));
      c.fillStyle = halo;
      c.fillRect(lightX - haloSize, lightY - haloSize, haloSize * 2, haloSize * 2);

      c.save();
      c.translate(cx, cy);
      c.rotate(-.22);
      for (let i = 0; i < 6; i++) {
        c.strokeStyle = rgba(i === 2 ? '#b5daff' : '#618deb', (.03 + buildup * .1) * (1 - i * .105));
        c.lineWidth = 1 + (i === 2 ? 1 : 0);
        c.beginPath();
        c.ellipse(0, 20, radius * (1.48 + i * .06), radius * (.22 + i * .027), 0, 0, Math.PI * 2);
        c.stroke();
      }
      c.restore();

      const disk = c.createRadialGradient(lightX, lightY, 0, cx, cy, radius * 1.43);
      disk.addColorStop(0, '#264672');
      disk.addColorStop(.29, '#111c34');
      disk.addColorStop(.67, '#050914');
      disk.addColorStop(1, '#02040a');
      c.fillStyle = disk;
      c.beginPath();
      c.arc(cx, cy, radius, 0, Math.PI * 2);
      c.fill();

      const rim = c.createLinearGradient(cx - radius, cy + radius, lightX, lightY);
      rim.addColorStop(0, rgba('#294880', .03));
      rim.addColorStop(.62, rgba('#4b86d4', .14));
      rim.addColorStop(1, rgba('#b3d8ff', .5 + buildup * .39));
      c.strokeStyle = rim;
      c.lineWidth = 2.5;
      c.beginPath();
      c.arc(cx, cy, radius, -Math.PI * 1.1, Math.PI * .27);
      c.stroke();

      const sweep = Math.sin(Math.PI * orbitalProgress(t, s.lead - .85, s.lead + 1.7));
      if (sweep > .001) {
        const flareY = lightY + (box.y - lightY) * orbitalProgress(since, -.65, .35);
        const flareX = lightX + (box.x - lightX) * orbitalProgress(since, -.65, .35);
        const flareWidth = 190 + sweep * 850;
        const flare = c.createLinearGradient(flareX - flareWidth, 0, flareX + flareWidth, 0);
        flare.addColorStop(0, rgba(s.iconColor, 0));
        flare.addColorStop(.35, rgba(s.iconColor, .21 * sweep));
        flare.addColorStop(.5, rgba('#d5ebff', .85 * sweep));
        flare.addColorStop(.65, rgba(s.iconColor, .21 * sweep));
        flare.addColorStop(1, rgba(s.iconColor, 0));
        c.fillStyle = flare;
        c.fillRect(flareX - flareWidth, flareY - 1, flareWidth * 2, 2);
        c.globalAlpha *= .24;
        c.fillRect(flareX - flareWidth, flareY - 6, flareWidth * 2, 12);
        c.globalAlpha = 1;
      }

      if (since >= 0) {
        const particleTime = since * 55 + 66 * (1 - Math.exp(-since * 2));
        c.save();
        c.translate(box.x, box.y);
        for (let i = 0; i < 52; i++) {
          const star = stars[i];
          const reach = particleTime * (1 + star.depth * 2);
          const dx = Math.cos(star.phase), dy = Math.sin(star.phase) * .56;
          const life = clamp(1 - since / (1.3 + star.depth * 2.4));
          c.strokeStyle = rgba('#9acbff', life * star.depth * .63);
          c.lineWidth = star.size;
          c.beginPath();
          c.moveTo(dx * (100 + reach), dy * (100 + reach));
          c.lineTo(dx * (100 + reach + life * 26), dy * (100 + reach + life * 26));
          c.stroke();
        }
        c.restore();

        const reveal = orbitalProgress(since, 0, s.reveal * .7);
        const settle = orbitalProgress(since, .15, s.reveal + 3.4);
        const glossPosition = -box.w * .72 + box.w * 1.44 * orbitalProgress(since, .45, 3.5);
        c.save();
        c.globalAlpha *= reveal;
        c.translate(box.x, box.y + 18 * (1 - reveal));
        c.scale(box.k * (1.12 - .12 * settle), box.k * (1.12 - .12 * settle));
        c.font = r.font(box.size);
        c.textAlign = 'center';
        c.textBaseline = 'middle';
        c.shadowColor = '#050b19';
        c.shadowBlur = 24;
        c.shadowOffsetY = 8;
        const metal = c.createLinearGradient(0, -box.size * .52, 0, box.size * .52);
        metal.addColorStop(0, '#7195bf');
        metal.addColorStop(.36, s.text);
        metal.addColorStop(.51, '#dceafa');
        metal.addColorStop(.54, '#9cb4ce');
        metal.addColorStop(.78, '#c9daed');
        metal.addColorStop(1, s.accent);
        c.fillStyle = metal;
        c.fillText(s.title, 0, 0);
        c.shadowBlur = 0;
        c.shadowOffsetY = 0;
        const gloss = c.createLinearGradient(glossPosition - 120, -72, glossPosition + 120, 70);
        gloss.addColorStop(0, rgba('#ffffff', 0));
        gloss.addColorStop(.5, rgba('#ecf8ff', .58));
        gloss.addColorStop(1, rgba('#ffffff', 0));
        c.fillStyle = gloss;
        c.fillText(s.title, 0, 0);
        c.restore();

        const counting = t >= countdown && t < cue;
        const countIndex = t >= countdown + 2 ? 2 : t >= countdown + 1 ? 1 : 0;
        const countElapsed = Math.max(0, t - (countdown + countIndex));
        const sub = counting || t >= cue ? 1 : 0;
        const text = counting ? String(3 - countIndex) :
          (s.showSubtitle ? s.subtitle.trim().toUpperCase() : '');
        if (text && sub > 0) {
          const letters = Array.from(text);
          c.save();
          c.globalAlpha *= sub;
          c.translate(box.x, s.subtitleY * 10.8 + 10 * (1 - sub));
          c.font = r.font(counting ? s.subtitleSize * 1.58 : s.subtitleSize);
          c.textBaseline = 'middle';
          const tracking = s.subtitleSpacing;
          const width = Math.max(1, letters.reduce((sum, ch) => sum + c.measureText(ch).width, 0)
            + Math.max(0, letters.length - 1) * tracking);
          c.scale(Math.min(1, 1380 / Math.max(1, width)), 1);
          let x = -width / 2;
          c.fillStyle = s.subtitleColor;
          for (const ch of letters) {
            c.fillText(ch, x, 0);
            x += c.measureText(ch).width + tracking;
          }
          c.strokeStyle = rgba('#7ca3d1', .72);
          c.lineWidth = 1.5;
          c.beginPath();
          for (const side of [-1, 1]) {
            c.moveTo(side * (width / 2 + 32), 1);
            c.lineTo(side * (width / 2 + 32 + 80 * sub), 1);
          }
          c.stroke();
          if (counting) {
            const fraction = clamp(countElapsed);
            c.lineWidth = 2.7;
            c.strokeStyle = rgba(s.iconColor, .45 + .55 * (1 - fraction) ** 3);
            c.beginPath();
            c.arc(0, 0, s.subtitleSize * 1.2, -Math.PI / 2,
              -Math.PI / 2 + (1 - fraction) * Math.PI * 2, false);
            c.stroke();
          }
          c.restore();
        }
      }

      c.globalAlpha = 1;
      vignette(c, .78);
      const bar = 128 * orbitalProgress(t, 0, 1.5);
      c.fillStyle = '#000000';
      c.fillRect(0, 0, 1920, bar);
      c.fillRect(0, 1080 - bar, 1920, bar);
      c.globalAlpha = 1 - opening * (1 - closing);
      if (s.transparent && !r.backgroundImage) c.globalCompositeOperation = 'destination-out';
      c.fillRect(0, 0, 1920, 1080);
    }

    const TEMPLATES={
      classic:{name:'Classic',group:'Classic',sound:'classic-sting.mp3',soundName:'Classic drum sting',defaults:{}},

      leader:{name:'Film Leader',group:'Movie',sound:'sounds/leader.mp3',soundName:'Projector countdown',
        labels:{accent:'Rings',iconColor:'Sweep'},
        defaults:{title:'Obskyra',subtitle:'presents',background:'#1b1712',text:'#f4ead2',accent:'#e8d9b0',subtitleColor:'#c9b78f',iconColor:'#6b5f4a',font:'georgia',weight:'700',fontSize:150,subtitleSize:54,subtitleSpacing:14,y:47,subtitleY:63,lead:3,reveal:.6,hold:1.6},
        draw(r,c,t) {
          const s=r.settings,{a,b}=phases(s,t),frame=Math.floor(t*24),R=rng(frame*7+3),flick=.86+R()*.14;
          c.save();c.translate((R()-.5)*7,(R()-.5)*7);c.globalAlpha=flick;
          if(t<s.lead) {
            const step=Math.min(2,Math.floor(a*3)),n=3-step,frac=a*3-step;
            c.fillStyle=rgba(s.accent,.07);c.fillRect(0,0,1920,1080);
            c.fillStyle=rgba(s.iconColor,.6);c.beginPath();c.moveTo(960,540);c.arc(960,540,1200,-Math.PI/2,-Math.PI/2+frac*Math.PI*2);c.closePath();c.fill();
            c.strokeStyle=s.accent;c.lineWidth=5;
            c.beginPath();c.moveTo(0,540);c.lineTo(1920,540);c.moveTo(960,0);c.lineTo(960,1080);c.stroke();
            c.lineWidth=9;for(const rad of [330,410]){c.beginPath();c.arc(960,540,rad,0,Math.PI*2);c.stroke();}
            c.fillStyle=s.text;c.font=r.font(440);c.textAlign='center';c.textBaseline='middle';c.fillText(String(n),960,560);
          } else {
            const e=ease(b),box=titleBox(r);
            c.save();c.translate(box.x,box.y);c.scale(box.k,box.k);
            c.globalAlpha*=e;c.strokeStyle=s.accent;c.lineWidth=4;
            const lw=(box.w/2+60)*e;
            for(const y of [-box.size*.78,box.size*.72]){c.beginPath();c.moveTo(-lw,y);c.lineTo(lw,y);c.stroke();}
            c.font=r.font(box.size);c.fillStyle=s.text;c.textAlign='center';c.textBaseline='middle';
            c.fillText(s.title,0,(1-e)*20);c.restore();
            subtitle(r,ease((b-.35)/.65));
          }
          grain(c,frame*13+1,160,.22);
          for(let i=0;i<3;i++)if(R()<.45){c.fillStyle=`rgba(255,255,255,${.12+R()*.18})`;c.fillRect(R()*1920,0,1+R()*2,1080);}
          if(R()<.3){c.fillStyle='rgba(0,0,0,.5)';c.beginPath();c.arc(R()*1920,R()*1080,3+R()*9,0,Math.PI*2);c.fill();}
          c.restore();vignette(c,.8);
        }},

      trailer:{name:'Epic Trailer',group:'Movie',sound:'sounds/trailer.mp3',soundName:'Trailer braams',
        labels:{accent:'Metal shade',iconColor:'Lens flare'},
        defaults:{title:'Obskyra',subtitle:'coming soon',background:'#000000',text:'#f5f7fa',accent:'#7f8fa6',subtitleColor:'#b8c4d4',iconColor:'#4fa8ff',font:'original',weight:'900',fontSize:160,subtitleSize:40,subtitleSpacing:22,y:47,subtitleY:62,lead:1.6,reveal:1.4,hold:1.6},
        draw(r,c,t) {
          const s=r.settings,{a,b}=phases(s,t),T=duration(s),push=1.1-.1*ease(t/T),D=rng(11);
          for(let i=0;i<80;i++){const x=(D()*1920+t*(10+D()*30))%1920,y=D()*1080,al=.15+.35*Math.abs(Math.sin(t*2+i));
            c.fillStyle=rgba(s.iconColor,al*.5);c.beginPath();c.arc(x,y,.8+D()*2.2,0,Math.PI*2);c.fill();}
          const flare=(at,len,y,width)=>{const k=clamp((t-at)/len);if(k<=0||k>=1)return;const e=Math.sin(k*Math.PI);
            c.save();c.globalCompositeOperation='lighter';
            const g=c.createLinearGradient(960-width,0,960+width,0);g.addColorStop(0,rgba(s.iconColor,0));g.addColorStop(.5,rgba(s.iconColor,e));g.addColorStop(1,rgba(s.iconColor,0));
            c.fillStyle=g;c.fillRect(960-width,y-3-e*3,width*2,6+e*6);
            const glow=c.createRadialGradient(960,y,0,960,y,220*e+1);glow.addColorStop(0,rgba('#ffffff',.8*e));glow.addColorStop(1,rgba(s.iconColor,0));
            c.fillStyle=glow;c.fillRect(960-240,y-240,480,480);c.restore();};
          flare(0,s.lead+.15,540,1100);
          if(b>0) {
            const box=titleBox(r);c.save();c.translate(box.x,box.y);c.scale(box.k*push,box.k*push);
            c.font=r.font(box.size);c.textAlign='center';c.textBaseline='middle';
            const g=c.createLinearGradient(0,-box.size*.5,0,box.size*.5);g.addColorStop(0,s.text);g.addColorStop(.55,mix(s.text,s.accent,.7));g.addColorStop(1,s.accent);
            const spread=(1-ease(b))*box.size*.5;
            chars(c,s.title,(ch,x,i,n,cw)=>{const centre=Math.abs(i-(n-1)/2)/Math.max(1,n/2);
              const u=clamp((b-centre*.35)/.5);if(u<=0)return;
              c.save();c.globalAlpha=ease(u);c.fillStyle=g;c.fillText(ch,(x+cw/2)*(1+spread/box.w*2),0);c.restore();});
            if(b>=1){const k=clamp((t-s.lead-s.reveal)/.9);if(k>0&&k<1){
              const sh=c.createLinearGradient(-box.w/2,0,box.w/2,0),p=k*1.4-.2;
              sh.addColorStop(clamp(p-.12),'rgba(255,255,255,0)');sh.addColorStop(clamp(p),'rgba(255,255,255,.85)');sh.addColorStop(clamp(p+.12),'rgba(255,255,255,0)');
              c.globalCompositeOperation='lighter';c.fillStyle=sh;c.fillText(s.title,0,0);}}
            c.restore();
            subtitle(r,ease((b-.55)/.45),{upper:true});
          }
          flare(s.lead-.05,.7,s.y*10.8,1300);
          const bar=110*ease(a);c.fillStyle='#000';c.fillRect(0,0,1920,bar);c.fillRect(0,1080-bar,1920,bar);
          vignette(c,.6);
        }},


      orbital:{name:'Orbital Boot',group:'Movie',sound:'sounds/orbital.mp3',soundName:'Orbital score and countdown',
        labels:{accent:'Metal shade',iconColor:'Flare and countdown',subtitle:'End cue',subtitleColor:'Cue colour',showSubtitle:'Show end cue'},
        defaults:{title:'Obskyra',subtitle:'Press start',background:'#030711',text:'#f5f7fa',accent:'#7f8fa6',
          subtitleColor:'#b8c4d4',iconColor:'#4fa8ff',font:'original',weight:'900',fontSize:201,
          subtitleSize:32,subtitleSpacing:12,y:48,subtitleY:62.5,lead:5,reveal:2.6,hold:7.4},
        draw:drawOrbital},

      curtain:{name:'Grand Curtain',group:'Movie',sound:'sounds/curtain.mp3',soundName:'Drumroll and fanfare',
        labels:{accent:'Curtains',iconColor:'Spotlight',text:'Gold title'},
        defaults:{title:'Obskyra',subtitle:'presents',background:'#0b0507',text:'#ffd56a',accent:'#b3122e',subtitleColor:'#f3e3c0',iconColor:'#fff1cf',font:'georgia',weight:'700',fontSize:160,subtitleSize:50,subtitleSpacing:10,y:47,subtitleY:64,lead:1.8,reveal:.8,hold:1.8},
        draw(r,c,t) {
          const s=r.settings,{b,h}=phases(s,t);
          const stage=c.createRadialGradient(960,1000,50,960,900,900);stage.addColorStop(0,rgba(s.iconColor,.28));stage.addColorStop(1,rgba(s.iconColor,0));
          c.fillStyle=stage;c.fillRect(0,0,1920,1080);
          if(b>0) {
            const box=titleBox(r),e=backOut(b),k=box.k*(.75+.25*e);
            c.save();c.translate(box.x,box.y);c.scale(k,k);c.globalAlpha=clamp(b*3);
            c.font=r.font(box.size);c.textAlign='center';c.textBaseline='middle';
            const g=c.createLinearGradient(0,-box.size*.5,0,box.size*.5);
            g.addColorStop(0,mix(s.text,'#ffffff',.4));g.addColorStop(.48,s.text);g.addColorStop(.52,mix(s.text,'#000000',.4));g.addColorStop(1,s.text);
            c.shadowColor=rgba(s.text,.6);c.shadowBlur=30;c.fillStyle=g;c.fillText(s.title,0,0);
            c.shadowBlur=0;c.lineWidth=2;c.strokeStyle=mix(s.text,'#000000',.5);c.strokeText(s.title,0,0);c.restore();
            const S=rng(77);
            for(let i=0;i<16;i++){const x=box.x+(S()-.5)*box.w*box.k*1.1,y=box.y+(S()-.5)*box.size*box.k*1.2,ph=S()*Math.PI*2;
              const tw=Math.max(0,Math.sin(t*5+ph))*clamp(b*2-1),z=10+S()*16;
              if(tw>0){c.save();c.translate(x,y);c.globalAlpha=tw;c.fillStyle='#fff';c.beginPath();
                for(let j=0;j<8;j++){const rad=j%2?z*.18:z;c.lineTo(Math.cos(j*Math.PI/4)*rad*tw,Math.sin(j*Math.PI/4)*rad*tw);}c.fill();c.restore();}}
            subtitle(r,ease((b-.5)/.5),{italic:true});
          }
          const o=ease(clamp((t-s.lead*.5)/(s.lead*.5+s.reveal*.6)));
          const panel=(side)=>{
            c.save();const off=o*1010,sway=Math.sin(t*3)*12*(1-o)+o*(1-o)*60;
            c.translate(side<0?-off:off,0);
            for(let i=0;i<12;i++){const x0=side<0?i*82:1920-(i+1)*82;
              const g=c.createLinearGradient(x0,0,x0+82,0);g.addColorStop(0,mix(s.accent,'#000000',.55));g.addColorStop(.5,mix(s.accent,'#ffffff',.12));g.addColorStop(1,mix(s.accent,'#000000',.55));
              c.fillStyle=g;c.beginPath();c.moveTo(x0,0);c.lineTo(x0+82,0);c.lineTo(x0+82+sway*side*-.3,1080);c.lineTo(x0+sway*side*-.3,1080);c.closePath();c.fill();}
            c.restore();};
          panel(-1);panel(1);
          if(o<1){const sx=960+Math.cos(t*2.2)*520*clamp(1-t/(s.lead*.5)),sy=480+Math.sin(t*3.1)*90*clamp(1-t/(s.lead*.5));
            const sp=c.createRadialGradient(sx,sy,10,sx,sy,330);sp.addColorStop(0,rgba(s.iconColor,.45*(1-o)));sp.addColorStop(1,rgba(s.iconColor,0));
            c.fillStyle=sp;c.fillRect(0,0,1920,1080);}
          c.fillStyle=mix(s.accent,'#000000',.35);c.fillRect(0,0,1920,70);
          c.beginPath();for(let x=0;x<=1920;x+=120){c.moveTo(x,70);c.arc(x+60,70,60,Math.PI,0,true);}c.fill();
          c.strokeStyle=s.text;c.lineWidth=5;c.beginPath();c.moveTo(0,68);c.lineTo(1920,68);c.stroke();
          vignette(c,.55);
        }},

      stage:{name:'Stage Lights',group:'Movie',sound:'sounds/stage.mp3',soundName:'Spotlight hits and fanfare',
        labels:{accent:'Spotlight colour',iconColor:'Stage glow'},
        defaults:{title:'Obskyra',subtitle:'',background:'#08060e',text:'#fff4dc',accent:'#ffca81',
          subtitleColor:'#e7c6af',iconColor:'#b45ef3',font:'original',weight:'900',fontSize:185,
          subtitleSize:38,subtitleSpacing:12,y:49,subtitleY:66,lead:3.1,reveal:1.2,hold:3.7},
        draw(r,c,t) {
          const s=r.settings,{a,b}=phases(s,t),box=titleBox(r);
          const cue=ease(b);
          c.save();c.translate(box.x,875);c.scale(1,.32);
          const floor=c.createRadialGradient(0,0,0,0,0,880);
          floor.addColorStop(0,rgba(s.iconColor,.18+.27*cue));
          floor.addColorStop(1,rgba(s.iconColor,0));
          c.fillStyle=floor;c.fillRect(-880,-880,1760,1760);c.restore();

          const spots=[
            {x:170,y:52,from:480,delay:.12,width:225},
            {x:1660,y:63,from:1460,delay:.33,width:245},
            {x:735,y:-16,from:1190,delay:.53,width:310},
            {x:1240,y:-22,from:650,delay:.73,width:300}
          ];
          c.save();c.globalCompositeOperation='lighter';
          for(const [i,spot] of spots.entries()){
            const uptime=s.lead ? a-spot.delay : 1;
            const power=ease(uptime/.075);
            if(!power)continue;
            const strike=1-clamp(uptime/.18);
            const colour=i%2?s.accent:s.iconColor;
            const aim=spot.from+(box.x+(i-1.5)*90-spot.from)*ease((uptime-.08)/.39);
            const target=aim+Math.sin(t*1.25+i)*72*(1-cue*.85);
            const stageY=855+i*8;
            const beam=c.createLinearGradient(spot.x,spot.y,target,stageY);
            beam.addColorStop(0,rgba(colour,power*(.46+.19*strike)));
            beam.addColorStop(.36,rgba(colour,.26*power));
            beam.addColorStop(1,rgba(colour,.045*power));
            c.fillStyle=beam;
            c.beginPath();c.moveTo(spot.x-17,spot.y);c.lineTo(spot.x+17,spot.y);
            c.lineTo(target+spot.width,stageY);c.quadraticCurveTo(target,stageY+77,target-spot.width,stageY);
            c.closePath();c.fill();
            c.save();c.translate(target,stageY);c.scale(1,.24);
            const pool=c.createRadialGradient(0,0,4,0,0,spot.width*1.27);
            pool.addColorStop(0,rgba(colour,.4*power));pool.addColorStop(1,rgba(colour,0));
            c.fillStyle=pool;c.fillRect(-390,-390,780,780);c.restore();
            const lamp=c.createRadialGradient(spot.x,spot.y,0,spot.x,spot.y,93);
            lamp.addColorStop(0,rgba('#fff6e6',.85*power));lamp.addColorStop(1,rgba(colour,0));
            c.fillStyle=lamp;c.fillRect(spot.x-94,spot.y-94,188,188);
          }
          c.restore();

          if(cue>0){
            c.save();c.translate(box.x,box.y+38*(1-cue));c.scale(box.k,box.k);
            c.globalAlpha=cue;c.font=r.font(box.size);c.textAlign='center';c.textBaseline='middle';
            c.shadowColor='#1e0d24';c.shadowBlur=30;c.shadowOffsetY=7;
            const gold=c.createLinearGradient(0,-box.size*.53,0,box.size*.59);
            gold.addColorStop(0,s.accent);gold.addColorStop(.38,s.text);
            gold.addColorStop(.58,s.text);gold.addColorStop(1,s.accent);
            c.fillStyle=gold;c.fillText(s.title,0,0);c.restore();
            subtitle(r,ease((b-.42)/.58),{upper:true});
          }
          vignette(c,.53);
        }},

      warp:{name:'Hyperspace',group:'Movie',sound:'sounds/warp.mp3',soundName:'Warp jump',
        labels:{accent:'Title glow',iconColor:'Stars'},
        defaults:{title:'Obskyra',subtitle:'studios',background:'#02030a',text:'#ffffff',accent:'#7b5cff',subtitleColor:'#c9d6ff',iconColor:'#a9dcff',font:'original',weight:'900',fontSize:160,subtitleSize:48,subtitleSpacing:30,y:47,subtitleY:63,lead:1.8,reveal:.9,hold:1.7},
        draw(r,c,t) {
          const s=r.settings,L=s.lead||.001,{b}=phases(s,t);
          const travel=t<L?.1*t+.7*t*t/L:.1*L+.7*L+.04*(t-L)+1.46/6*(1-Math.exp(-6*(t-L)));
          const speed=t<L?.1+1.4*t/L:.04+1.46*Math.exp(-6*(t-L));
          for(const [col,x,y,rad] of [[s.accent,700,420,700],[s.iconColor,1300,700,600]]){
            const g=c.createRadialGradient(x,y,0,x,y,rad*(1+.05*Math.sin(t)));g.addColorStop(0,rgba(col,.22));g.addColorStop(1,rgba(col,0));c.fillStyle=g;c.fillRect(0,0,1920,1080);}
          const S=rng(5);c.save();c.globalCompositeOperation='lighter';c.lineCap='round';
          for(let i=0;i<420;i++){const ang=S()*Math.PI*2,d=S(),w=.6+S()*2;
            const u=(d+travel)%1,tail=Math.max(0,u-Math.min(.3,speed*.09));
            const pos=v=>40+Math.pow(v,3)*1200;
            const x1=960+Math.cos(ang)*pos(tail),y1=540+Math.sin(ang)*pos(tail),x2=960+Math.cos(ang)*pos(u),y2=540+Math.sin(ang)*pos(u);
            c.strokeStyle=rgba(s.iconColor,.25+.75*u);c.lineWidth=w*(.5+u*1.5);c.beginPath();c.moveTo(x1,y1);c.lineTo(x2+.1,y2);c.stroke();}
          c.restore();
          if(b>0) {
            const box=titleBox(r),k=box.k*(1+.45*(1-ease(b)));
            c.save();c.translate(box.x,box.y);c.scale(k,k);c.globalAlpha=ease(b);
            c.font=r.font(box.size);c.textAlign='center';c.textBaseline='middle';
            c.shadowColor=s.accent;c.shadowBlur=60;c.fillStyle=s.text;c.fillText(s.title,0,0);
            c.shadowBlur=18;c.fillText(s.title,0,0);c.restore();
            subtitle(r,ease((b-.4)/.6),{upper:true,glow:s.accent,blur:20});
          }
          const flash=t>=L?Math.max(0,1-(t-L)/.4):Math.pow(clamp((t-L*.85)/(L*.15)),2)*.6;
          if(flash>0){c.fillStyle=`rgba(255,255,255,${flash})`;c.fillRect(0,0,1920,1080);}
          vignette(c,.5);
        }},

      noir:{name:'Noir Mystery',group:'Movie',sound:'sounds/noir.mp3',soundName:'Rain, piano and typewriter',
        labels:{accent:'Window light',iconColor:'Rain'},
        defaults:{title:'Obskyra',subtitle:'a mystery in the making',background:'#0c0c0e',text:'#efe9dc',accent:'#d9b44a',subtitleColor:'#a59f93',iconColor:'#9aa3ad',font:'monospace',weight:'700',fontSize:140,subtitleSize:52,subtitleSpacing:2,y:47,subtitleY:62,lead:1.4,reveal:1.6,hold:1.6},
        draw(r,c,t) {
          const s=r.settings,{a,b,r:since}=phases(s,t);
          c.save();c.globalAlpha=.55*ease(a*1.5);
          for(let i=0;i<8;i++){c.fillStyle=rgba(s.accent,.11);c.beginPath();
            const x=-500+i*170+Math.sin(t*.7)*10;c.moveTo(x,0);c.lineTo(x+110,0);c.lineTo(x+110+760,1080);c.lineTo(x+760,1080);c.closePath();c.fill();}
          c.restore();
          const D=rng(21);c.save();c.strokeStyle=rgba(s.iconColor,.35);c.lineWidth=1.6;c.beginPath();
          for(let i=0;i<170;i++){const x=D()*2100-90,y=(D()*1200+t*(1400+D()*500))%1200-100,len=28+D()*30;c.moveTo(x,y);c.lineTo(x-len*.18,y+len);}
          c.stroke();c.restore();
          if(b<=0&&Math.floor(t*2.4)%2===0&&t>s.lead*.4){const box=titleBox(r);c.save();c.translate(box.x,box.y);c.scale(box.k,box.k);
            c.fillStyle=s.text;c.fillRect(-box.w/2,-box.size*.42,box.size*.45,box.size*.84);c.restore();}
          if(b>0) {
            const box=titleBox(r);c.save();c.translate(box.x,box.y);c.scale(box.k,box.k);
            c.font=r.font(box.size);c.textAlign='left';c.textBaseline='middle';c.fillStyle=s.text;
            const J=rng(9);let last=-box.w/2,count=0;
            chars(c,s.title,(ch,x,i,n,cw)=>{const at=i/Math.max(1,n)*.85;const jy=(J()-.5)*8,ink=.75+J()*.25;
              if(b>=at){c.globalAlpha=ink;c.fillText(ch,x,jy);last=x+cw;count++;}});
            const n=Array.from(s.title).length;
            if(count<n||Math.floor(since*2.4)%2===0){c.globalAlpha=1;c.fillRect(last+8,-box.size*.42,box.size*.45,box.size*.84);}
            c.restore();
            subtitle(r,ease((b-.85)/.15)*(.6+.4*ease(phases(s,t).h*2)),{italic:true});
          }
          const fl=t-s.lead*.3;if(fl>0&&fl<.25){c.fillStyle=`rgba(220,230,255,${(fl<.05||fl>.12&&fl<.17)?.25:0})`;c.fillRect(0,0,1920,1080);}
          grain(c,Math.floor(t*24)+400,120,.15);vignette(c,.85);
        }},

      neon:{name:'Neon Sign',group:'Cool',sound:'sounds/neon.mp3',soundName:'Neon buzz',
        labels:{accent:'Title glow',text:'Tube core',iconColor:'Bricks',subtitleColor:'Second neon'},
        defaults:{title:'Obskyra',subtitle:'open late',background:'#08060c',text:'#ffe6fb',accent:'#ff3fd2',subtitleColor:'#5ef2ff',iconColor:'#3a2532',font:'original',weight:'700',fontSize:170,subtitleSize:60,subtitleSpacing:12,y:46,subtitleY:64,lead:1,reveal:1.2,hold:1.8},
        draw(r,c,t) {
          const s=r.settings,{a,b,r:since}=phases(s,t),q=since/(s.reveal/1.2);
          const on=b>0&&lit(NEON_TITLE,q),subOn=b>0&&lit(NEON_SUB,q),hum=.94+.06*Math.sin(t*47);
          c.save();c.globalAlpha=.35+.65*ease(a);
          for(let row=0;row<19;row++)for(let col=-1;col<15;col++){const x=col*140+(row%2)*70,y=row*60;
            c.fillStyle=mix(s.iconColor,s.background,((row*7+col*3)%5)/12);c.fillRect(x+4,y+4,132,52);}
          c.restore();
          const box=titleBox(r);
          if(on){const g=c.createRadialGradient(box.x,box.y,50,box.x,box.y,1000);g.addColorStop(0,rgba(s.accent,.35*hum));g.addColorStop(1,rgba(s.accent,0));c.fillStyle=g;c.fillRect(0,0,1920,1080);}
          c.save();c.translate(box.x,box.y);c.scale(box.k,box.k);
          c.font=r.font(box.size);c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';
          if(!on){c.strokeStyle=rgba(s.text,.14);c.lineWidth=8;c.strokeText(s.title,0,0);}
          else {c.globalAlpha=hum;c.shadowColor=s.accent;c.shadowBlur=60;c.strokeStyle=s.accent;c.lineWidth=12;c.strokeText(s.title,0,0);
            c.shadowBlur=20;c.strokeStyle=s.text;c.lineWidth=4.5;c.strokeText(s.title,0,0);}
          c.restore();
          if(s.showSubtitle&&s.subtitle){
            if(subOn)subtitle(r,hum,{glow:s.subtitleColor,blur:30});
            else subtitle(r,.18,{color:mix(s.subtitleColor,'#000000',.4)});
          }
          vignette(c,.7);
        }},

      glitch:{name:'Glitch Signal',group:'Cool',sound:'sounds/glitch.mp3',soundName:'Digital glitches',
        labels:{accent:'Red split',iconColor:'Cyan split'},
        defaults:{title:'Obskyra',subtitle:'signal acquired',background:'#050507',text:'#ffffff',accent:'#ff2a6d',subtitleColor:'#d1f7ff',iconColor:'#05d9e8',font:'original',weight:'900',fontSize:170,subtitleSize:44,subtitleSpacing:16,y:46,subtitleY:63,lead:.9,reveal:.9,hold:1.8},
        draw(r,c,t) {
          const s=r.settings,{a,b,h}=phases(s,t),frame=Math.floor(t*30),R=rng(frame*31+7);
          if(t<s.lead){const n=40-Math.floor(a*20);
            for(let i=0;i<n;i++){const col=[s.accent,s.iconColor,'#ffffff','#222230'][Math.floor(R()*4)];c.fillStyle=rgba(col,.15+R()*.5);
              c.fillRect(R()*1920-200,R()*1080,100+R()*900,2+R()*40);}
            grain(c,frame,500,.5);}
          const burst=(b>0&&b<1&&R()<.55)||(h>.3&&h<.34)||(h>.7&&h<.73);
          if(b>0){
            const box=titleBox(r),dx=50*(1-ease(b))+(burst?20+R()*30:3);
            const drawTitle=()=>{c.save();c.translate(box.x,box.y);c.scale(box.k,box.k);c.font=r.font(box.size);c.textAlign='center';c.textBaseline='middle';
              c.globalCompositeOperation='lighter';c.fillStyle=s.accent;c.fillText(s.title,-dx,0);c.fillStyle=s.iconColor;c.fillText(s.title,dx,0);
              c.globalCompositeOperation='source-over';c.fillStyle=s.text;c.globalAlpha=.92;c.fillText(s.title,0,0);c.restore();};
            c.save();c.globalAlpha=clamp(b*4);
            if(burst){let y=box.y-box.size*box.k;const bottom=box.y+box.size*box.k;
              while(y<bottom){const hgt=8+R()*40;c.save();c.beginPath();c.rect(0,y,1920,hgt);c.clip();c.translate((R()-.5)*(R()<.4?160:20),0);drawTitle();c.restore();y+=hgt;}}
            else drawTitle();
            c.restore();
            const glyphs='#%&@$/\\<>01=+*?';
            subtitle(r,clamp((b-.3)*4),{upper:true,reveal:(i,n)=>b>.35+.4*i/n?1:.7,swap:(ch,i,n)=>b>.45+.5*i/n||ch===' '?ch:glyphs[Math.floor(rng(frame*97+i)()*glyphs.length)]});
          }
          c.fillStyle='rgba(0,0,0,.22)';for(let y=(frame*2)%4;y<1080;y+=4)c.fillRect(0,y,1920,1.5);
          if(burst||t<s.lead){c.fillStyle=rgba(R()<.5?s.accent:s.iconColor,.12);c.fillRect(0,R()*1080,1920,4+R()*20);}
          vignette(c,.6);
        }},

      synthwave:{name:'Retro Drive',group:'Cool',sound:'sounds/synthwave.mp3',soundName:'Synthwave arpeggio',
        labels:{accent:'Grid & sun',iconColor:'Sun top',text:'Chrome'},
        defaults:{title:'Obskyra',subtitle:'night drive',background:'#0b0221',text:'#e8f4ff',accent:'#ff2fb9',subtitleColor:'#ff5ad9',iconColor:'#ffd319',font:'original',weight:'900',fontSize:170,subtitleSize:70,subtitleSpacing:2,y:34,subtitleY:51,lead:1.4,reveal:1,hold:2},
        draw(r,c,t) {
          const s=r.settings,{a,b,h}=phases(s,t),hz=650;
          const sky=c.createLinearGradient(0,0,0,hz);sky.addColorStop(0,rgba(s.background,0));sky.addColorStop(1,rgba(s.accent,.45));c.fillStyle=sky;c.fillRect(0,0,1920,hz);
          const S=rng(3);for(let i=0;i<90;i++){c.fillStyle=`rgba(255,255,255,${.3+.5*Math.abs(Math.sin(t*1.5+i))})`;c.fillRect(S()*1920,S()*hz*.85,2,2);}
          const sunY=hz-30+330*(1-ease(a)),rad=290;
          c.save();c.beginPath();c.rect(0,0,1920,hz);c.clip();c.beginPath();
          c.rect(0,0,1920,sunY-rad*.1);
          for(let i=0;i<7;i++){const y=sunY-rad*.1+i*42+(t*20)%42,gap=4+i*3.2;c.rect(0,y+gap,1920,42-gap);}
          c.clip();const sg=c.createLinearGradient(0,sunY-rad,0,sunY+rad);sg.addColorStop(0,s.iconColor);sg.addColorStop(1,s.accent);
          c.fillStyle=sg;c.shadowColor=s.accent;c.shadowBlur=60;c.beginPath();c.arc(960,sunY,rad,0,Math.PI*2);c.fill();c.restore();
          const fg=c.createLinearGradient(0,hz,0,1080);fg.addColorStop(0,mix(s.background,s.accent,.25));fg.addColorStop(1,s.background);c.fillStyle=fg;c.fillRect(0,hz,1920,1080-hz);
          c.save();c.strokeStyle=s.accent;c.shadowColor=s.accent;c.shadowBlur=14;c.lineWidth=2.5;c.beginPath();
          const scroll=(t*1.6)%1;
          for(let i=0;i<16;i++){const z=i+1-scroll;if(z<=.05)continue;const y=hz+430/z;if(y>1080)continue;c.moveTo(0,y);c.lineTo(1920,y);}
          for(let i=-14;i<=14;i++){c.moveTo(960+i*18,hz);c.lineTo(960+i*260,1080);}
          c.moveTo(0,hz);c.lineTo(1920,hz);c.stroke();c.restore();
          if(b>0){
            const box=titleBox(r),drop=(1-backOut(b))*-260;
            c.save();c.translate(box.x,box.y+drop);c.scale(box.k,box.k);c.globalAlpha=clamp(b*3);
            c.font=r.font(box.size);c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';
            const g=c.createLinearGradient(0,-box.size*.45,0,box.size*.45);
            g.addColorStop(0,s.text);g.addColorStop(.47,mix(s.text,'#4a8cff',.55));g.addColorStop(.5,'#1a0b33');g.addColorStop(.56,mix(s.accent,'#ffffff',.25));g.addColorStop(1,s.text);
            c.shadowColor=s.accent;c.shadowBlur=30;c.lineWidth=10;c.strokeStyle='#1a0b33';c.strokeText(s.title,0,0);
            c.shadowBlur=0;c.fillStyle=g;c.fillText(s.title,0,0);
            const k=clamp(h*2.2);if(k>0&&k<1){const p=k*1.4-.2,sh=c.createLinearGradient(-box.w/2,-box.size/2,box.w/2,box.size/2);
              sh.addColorStop(clamp(p-.08),'rgba(255,255,255,0)');sh.addColorStop(clamp(p),'rgba(255,255,255,.9)');sh.addColorStop(clamp(p+.08),'rgba(255,255,255,0)');
              c.globalCompositeOperation='lighter';c.fillStyle=sh;c.fillText(s.title,0,0);}
            c.restore();
            subtitle(r,clamp((b-.55)*4),{italic:true,glow:s.subtitleColor,blur:26,stroke:'#1a0b33',rotate:-.07,scale:.6+.4*backOut((b-.55)/.45)});
          }
        }},

      arcade:{name:'Pixel Start',group:'Cool',sound:'sounds/arcade.mp3',soundName:'Chiptune fanfare',
        labels:{accent:'Block shadow',iconColor:'Loading bar'},
        defaults:{title:'Obskyra',subtitle:'press start',background:'#0b0b1e',text:'#ffe14d',accent:'#ff4d6d',subtitleColor:'#ffffff',iconColor:'#4dd2ff',font:'monospace',weight:'700',fontSize:150,subtitleSize:50,subtitleSpacing:0,y:44,subtitleY:66,lead:1.2,reveal:1,hold:1.8},
        draw(r,c,t) {
          const s=r.settings,{a,b,r:since}=phases(s,t),S=rng(8);
          for(let i=0;i<70;i++){const z=1+Math.floor(S()*3),x=(S()*1920-t*60*z)%1920;c.fillStyle=`rgba(255,255,255,${.2*z})`;c.fillRect(Math.floor((x+1920)%1920/6)*6,Math.floor(S()*180)*6,4*z,4*z);}
          if(t<s.lead||b<.25){const al=t<s.lead?1:1-b*4;c.save();c.globalAlpha=al;
            c.strokeStyle=s.iconColor;c.lineWidth=8;c.strokeRect(660,700,600,60);
            const seg=Math.floor(a*10);c.fillStyle=s.iconColor;for(let i=0;i<seg;i++)c.fillRect(674+i*58,714,48,32);c.restore();}
          if(b>0){
            const box=titleBox(r),p=pixels(r,s.title,22),block=Math.min(30,Math.max(6,box.w*box.k/p.w));
            const P=rng(Array.from(s.title).length*13+5),spots=[];
            for(const [px,py] of p.list){const sx=P()*1920,sy=-100-P()*500,delay=P()*.45,u=backOut(clamp((b-delay)/.5));
              if(b<delay)continue;
              const tx=box.x+px*block,ty=box.y+py*block;spots.push([Math.round(sx+(tx-sx)*u),Math.round(sy+(ty-sy)*u)]);}
            const drop=Math.max(3,block*.5);
            c.fillStyle=s.accent;for(const [x,y] of spots)c.fillRect(x+drop,y+drop,block,block);
            c.fillStyle=s.text;for(const [x,y] of spots)c.fillRect(x,y,block,block);
            if(s.showSubtitle&&s.subtitle&&b>.8&&(b<1||Math.floor(since*2.4)%2===0)){
              const q=pixels(r,s.subtitle.toUpperCase(),16),sb=Math.max(3,Math.min(s.subtitleSize/12,1600/q.w));
              c.fillStyle=s.subtitleColor;for(const [px,py] of q.list)c.fillRect(s.x*19.2+px*sb,s.subtitleY*10.8+py*sb,sb-.5,sb-.5);}
            const spark=clamp((b-.9)*3);if(spark>0&&spark<1){const K=rng(4);for(let i=0;i<10;i++){const ang=K()*Math.PI*2,d=200+spark*500*K();
              c.fillStyle=i%2?s.text:s.iconColor;c.fillRect(box.x+Math.cos(ang)*d,box.y+Math.sin(ang)*d*.5,14,14);}}
          }
          c.fillStyle='rgba(0,0,0,.18)';for(let y=0;y<1080;y+=6)c.fillRect(0,y,1920,2);
        }},

      cabinet:{name:'Cabinet Power-On',group:'Cool',sound:'sounds/cabinet.mp3?v=e370a4b4857d',soundName:'CRT relay, tube whine and impact',
        labels:{accent:'Colour fringe',iconColor:'CRT phosphor'},
        defaults:{title:'Obskyra',subtitle:'',background:'#03060d',text:'#efffff',accent:'#9d69ec',
          subtitleColor:'#b3e9ef',iconColor:'#4ce7df',font:'original',weight:'900',fontSize:226,
          subtitleSize:35,subtitleSpacing:10,y:48,subtitleY:66,lead:2.2,reveal:1.1,hold:2.7},
        draw(r,c,t) {
          const s=r.settings,{a,b}=phases(s,t),box=titleBox(r);
          const alive=ease((a-.045)/.56);
          const focus=ease(b/.82);
          const revealAt=t-s.lead;
          const hit=revealAt<0?0:Math.exp(-7*revealAt);
          const cx=box.x,cy=box.y;
          const horizonY=cy+(1-focus)*12;
          c.save();
          c.globalCompositeOperation='screen';
          const bloom=c.createRadialGradient(cx,cy,0,cx,cy,1110);
          bloom.addColorStop(0,rgba(s.iconColor,alive*(.22+.16*hit)));
          bloom.addColorStop(.28,rgba(s.iconColor,alive*.09));
          bloom.addColorStop(.58,rgba(s.accent,alive*.105));
          bloom.addColorStop(1,rgba(s.accent,0));
          c.fillStyle=bloom;c.fillRect(0,0,1920,1080);

          // Briefly concentrate the raster into a line, then let the scan fill the glass.
          const ignition=Math.sin(Math.PI*clamp((a-.03)/.68));
          const height=2+alive*390;
          const raster=c.createLinearGradient(0,horizonY-height,0,horizonY+height);
          raster.addColorStop(0,rgba(s.iconColor,0));
          raster.addColorStop(.43,rgba(s.iconColor,.055*alive));
          raster.addColorStop(.5,rgba(s.iconColor,.11*alive));
          raster.addColorStop(.57,rgba(s.accent,.06*alive));
          raster.addColorStop(1,rgba(s.accent,0));
          c.fillStyle=raster;c.fillRect(0,horizonY-height,1920,height*2);
          const line=c.createLinearGradient(0,0,1920,0);
          line.addColorStop(0,rgba(s.iconColor,0));
          line.addColorStop(.24,rgba(s.accent,.38*(ignition+hit*.35)));
          line.addColorStop(.5,rgba(s.text,.83*ignition+.26*hit));
          line.addColorStop(.79,rgba(s.iconColor,.32*(ignition+hit*.35)));
          line.addColorStop(1,rgba(s.iconColor,0));
          c.fillStyle=line;c.fillRect(0,horizonY-1,1920,2);
          c.globalAlpha=.23;c.fillRect(0,horizonY-10,1920,20);c.globalAlpha=1;

          for(let i=0;i<4;i++){
            const sync=clamp((a-.22-i*.085)/.43);
            const strength=Math.sin(Math.PI*sync)*(1-focus);
            if(strength<=.001)continue;
            const y=horizonY+(i%2?1:-1)*(30+sync*(245+i*42));
            const band=c.createLinearGradient(180,0,1740,0);
            band.addColorStop(0,rgba(s.iconColor,0));
            band.addColorStop(.34,rgba(s.iconColor,.26*strength));
            band.addColorStop(.62,rgba(s.accent,.31*strength));
            band.addColorStop(1,rgba(s.accent,0));
            c.fillStyle=band;c.fillRect(180,y,1560,2);
            c.globalAlpha=.23;c.fillRect(180,y-6,1560,14);c.globalAlpha=1;
          }

          const staticRng=rng(306);
          for(let i=0;i<85;i++){
            const x=staticRng()*2080-80,travel=.3+staticRng()*.7;
            const y=horizonY+(staticRng()-.5)*1200;
            const wave=(.65+.35*Math.sin(t*3+i))*(1+hit);
            const dx=(x-cx)*(.22*(1-alive)+t*.018*travel);
            c.fillStyle=rgba(i%5?s.iconColor:s.accent,.18*travel*alive*wave);
            c.fillRect(x+dx,y,2+14*travel*(1-focus*.73),1+travel);
          }
          c.restore();

          if(alive>0){
            c.save();
            c.strokeStyle=rgba(s.iconColor,.13*alive+.08*hit);c.lineWidth=2;
            c.beginPath();
            const margin=124+38*(1-alive),length=54+80*alive;
            for(const sx of [-1,1])for(const sy of [-1,1]){
              const x=960+sx*(960-margin),y=540+sy*(540-margin);
              c.moveTo(x-sx*length,y);c.lineTo(x,y);c.lineTo(x,y-sy*35);
            }
            c.stroke();
            c.restore();
          }

          if(b>0){
            const fit=Math.min(box.k,1510/box.w);
            const width=box.w/2;
            const h=box.size;
            const separation=(1-focus)*18+hit*8;
            c.save();c.translate(cx,cy);c.scale(fit,fit);c.transform(1,0,-.06*(1-focus),1,0,0);
            c.textAlign='center';c.textBaseline='middle';c.font=r.font(h);
            c.globalAlpha=ease(b/.18);
            c.beginPath();
            c.rect(-width-32,-h*.65,(box.w+64)*ease(b/.68),h*1.3);
            c.clip();
            c.fillStyle=rgba(s.accent,.53*(1-focus)+.13);c.fillText(s.title,-separation,2);
            c.fillStyle=rgba(s.iconColor,.62*(1-focus)+.18);c.fillText(s.title,separation,-2);

            const face=c.createLinearGradient(0,-h*.52,0,h*.54);
            face.addColorStop(0,s.text);face.addColorStop(.43,s.text);
            face.addColorStop(.58,mix(s.text,s.iconColor,.27));face.addColorStop(1,s.iconColor);
            c.shadowColor=s.iconColor;c.shadowBlur=21+28*hit;
            c.fillStyle=face;c.fillText(s.title,0,0);
            c.restore();

            const rule=ease((b-.46)/.54);
            const span=Math.min(300,box.w*fit*.27)*rule;
            const stroke=c.createLinearGradient(cx-span-1,0,cx+span+1,0);
            stroke.addColorStop(0,rgba(s.accent,0));stroke.addColorStop(.5,rgba(s.iconColor,.92*rule));
            stroke.addColorStop(1,rgba(s.accent,0));
            c.fillStyle=stroke;c.fillRect(cx-span,cy+box.size*fit*.38+42,span*2,2);
            subtitle(r,ease((b-.62)/.38),{upper:true});
          }

          c.fillStyle=rgba('#000000',.17*alive);
          for(let y=4;y<1080;y+=8)c.fillRect(0,y,1920,1);
          vignette(c,.66);
        }},

      woofer:{name:'Woofer Wrecker',group:'Cool',sound:'sounds/woofer.mp3?v=0550a0505f66',soundName:'Heavy bass drop and sustained low end',
        labels:{accent:'Speaker rim',iconColor:'Pressure rings'},
        defaults:{title:'Obskyra',subtitle:'',background:'#0b0809',text:'#fff1dd',accent:'#ff803e',
          subtitleColor:'#e6af86',iconColor:'#ff542c',font:'original',weight:'900',fontSize:192,
          subtitleSize:35,subtitleSpacing:11,y:48,subtitleY:66,lead:2.2,reveal:1.2,hold:3},
        draw(r,c,t) {
          const s=r.settings,{a,b}=phases(s,t),box=titleBox(r),elapsed=t-s.lead;
          const pulses=[0,.84];
          const pulse=(at,decay)=>elapsed<at?0:Math.exp(-(elapsed-at)*decay);
          const hit=pulse(0,5)+pulse(.84,6)*.47;
          const lit=.26+.42*ease(a)+.32*clamp(hit);
          const speakerX=1170-122*ease(a),speakerY=540;
          const zoom=1.16+.14*ease(a)+.055*Math.min(1,hit);
          const excursion=elapsed<0?0:Math.sin(elapsed*29)*hit;
          const atmosphere=c.createRadialGradient(speakerX,speakerY,12,speakerX,speakerY,1120);
          atmosphere.addColorStop(0,rgba(s.accent,.24*lit));
          atmosphere.addColorStop(.53,rgba(s.iconColor,.14*lit));
          atmosphere.addColorStop(1,rgba(s.iconColor,0));
          c.fillStyle=atmosphere;c.fillRect(0,0,1920,1080);

          c.save();c.translate(speakerX,speakerY);c.scale(zoom,zoom);
          function disk(radius,fill) {
            c.fillStyle=fill;c.beginPath();c.arc(0,0,radius,0,Math.PI*2);c.fill();
          }
          const housing=c.createLinearGradient(-350,-466,308,466);
          housing.addColorStop(0,'#3d3433');
          housing.addColorStop(.20,'#171416');
          housing.addColorStop(.67,'#0c0b0e');housing.addColorStop(1,'#231c20');
          disk(478,'#060507');disk(466,housing);disk(421,'#0b090d');
          for(let i=0;i<8;i++){
            const angle=i*Math.PI/4+Math.PI/8;
            c.save();c.translate(Math.cos(angle)*445,Math.sin(angle)*445);c.rotate(angle);
            disk(12,'#070608');disk(7,'#342c2b');c.fillStyle='#110d0e';c.fillRect(-5,-1,10,2);
            c.restore();
          }

          const surround=c.createRadialGradient(0,0,285,0,0,422);
          surround.addColorStop(0,'#08070a');surround.addColorStop(.66,'#0d0b10');
          surround.addColorStop(.83,'#2a2227');surround.addColorStop(1,'#111015');
          disk(418,surround);
          const cone=c.createRadialGradient(-47,-54,64,0,0,368);
          cone.addColorStop(0,'#0e0d10');cone.addColorStop(.46,'#242025');
          cone.addColorStop(.86,'#161318');cone.addColorStop(1,'#0d0c10');
          const depth=1+excursion*.042;
          c.save();c.scale(depth,depth);
          disk(354,cone);
          for(let i=0;i<24;i++){
            c.strokeStyle=rgba(i%4?'#a08c8e':s.accent,i%4?.085:.13*lit);
            c.lineWidth=i%4?1:1.8;
            c.beginPath();c.arc(0,0,130+i*9.3,0,Math.PI*2);c.stroke();
          }
          const dustCap=c.createRadialGradient(-58,-47,5,0,0,146);
          dustCap.addColorStop(0,'#332c30');dustCap.addColorStop(.66,'#151218');dustCap.addColorStop(1,'#09080a');
          disk(137,dustCap);
          c.restore();

          c.strokeStyle=rgba(s.accent,.52*lit);c.lineWidth=3;
          c.beginPath();c.arc(0,0,469,-2.88,-.30);c.stroke();
          c.strokeStyle=rgba(s.iconColor,.15+.22*clamp(hit));c.lineWidth=2;
          c.beginPath();c.arc(0,0,397,.18,2.87);c.stroke();
          c.restore();

          c.save();c.globalCompositeOperation='lighter';
          const angleRng=rng(733);
          for(let i=0;i<64;i++){
            const angle=angleRng()*Math.PI*2,offset=325+angleRng()*490;
            const speed=.35+angleRng()*1.65;
            const glow=(.18+.82*angleRng())*(.31+.49*ease(a)+.24*hit);
            const distance=offset+t*speed*13+hit*34*speed;
            const x=speakerX+Math.cos(angle)*distance,y=speakerY+Math.sin(angle)*distance;
            c.fillStyle=rgba(s.accent,.55*glow);
            c.fillRect(x,y,1+speed*(1.3+hit*1.8),1+speed);
          }
          for(const at of pulses){
            const since=elapsed-at;
            if(since<0||since>1.1)continue;
            const strength=(1-since/1.1)**2*(at?.58:1);
            for(let i=0;i<2;i++){
              c.lineWidth=3+strength*12;
              c.strokeStyle=rgba(i?s.iconColor:s.accent,strength*(i?.38:.62));
              c.beginPath();c.arc(speakerX,speakerY,(306+i*38)*zoom+since*800,0,Math.PI*2);c.stroke();
            }
          }
          c.restore();

          if(b>0){
            const reveal=ease(b/.66);
            const fit=Math.min(box.k,1550/box.w);
            const kick=1+.09*hit-.025*Math.sin(17*elapsed)*hit;
            c.save();c.translate(box.x,box.y+24*(1-reveal));c.scale(fit*kick,fit*kick);
            c.globalAlpha=reveal;c.font=r.font(box.size);c.textAlign='center';c.textBaseline='middle';
            c.shadowColor='#080406';c.shadowBlur=26;c.shadowOffsetY=8;
            c.strokeStyle='#170a09';c.lineWidth=6.5;c.strokeText(s.title,0,0);
            const face=c.createLinearGradient(0,-box.size*.46,0,box.size*.53);
            face.addColorStop(0,s.text);face.addColorStop(.42,s.text);
            face.addColorStop(.80,mix(s.text,s.accent,.45));face.addColorStop(1,s.accent);
            c.fillStyle=face;c.fillText(s.title,0,0);
            c.restore();
            subtitle(r,ease((b-.57)/.43),{upper:true});
          }
          vignette(c,.59);
        }},

      surge:{name:'Power Surge',group:'Cool',sound:'sounds/surge.mp3',soundName:'Energy riser and impact',
        labels:{accent:'Energy',iconColor:'Particles'},
        defaults:{title:'Obskyra',subtitle:'charged up',background:'#03040a',text:'#ffffff',accent:'#00e5ff',subtitleColor:'#9feaff',iconColor:'#8a5cff',font:'original',weight:'900',fontSize:170,subtitleSize:46,subtitleSpacing:20,y:47,subtitleY:64,lead:1.3,reveal:.7,hold:2},
        draw(r,c,t) {
          const s=r.settings,{a,b}=phases(s,t),L=s.lead,since=t-L;
          const shake=since>0?28*Math.exp(-6*since):a*a*6,Q=rng(Math.floor(t*40)+9);
          c.save();c.translate((Q()-.5)*shake,(Q()-.5)*shake);
          const cx=s.x*19.2,cy=s.y*10.8;
          if(t<L){const S=rng(2);c.save();c.globalCompositeOperation='lighter';
            for(let i=0;i<140;i++){const ang=S()*Math.PI*2,r0=300+S()*800,delay=S()*.5,u=ease(clamp((a-delay)/(1-delay))),rad=r0*(1-u),an=ang+u*3;
              if(a<delay)continue;c.fillStyle=rgba(i%3?s.iconColor:s.accent,.4+.6*u);c.beginPath();c.arc(cx+Math.cos(an)*rad,cy+Math.sin(an)*rad,2+u*3,0,Math.PI*2);c.fill();}
            const orb=20+90*a*a*(1+.08*Math.sin(t*30)),g=c.createRadialGradient(cx,cy,0,cx,cy,orb*2.5);
            g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(.25,rgba(s.accent,.9));g.addColorStop(1,rgba(s.accent,0));c.fillStyle=g;c.fillRect(cx-orb*3,cy-orb*3,orb*6,orb*6);
            if(a>.3){const B=rng(Math.floor(t*20)+50);c.strokeStyle=s.accent;c.shadowColor=s.accent;c.shadowBlur=20;c.lineWidth=3;
              for(let k=0;k<5;k++){let ang=B()*Math.PI*2,x=cx,y=cy;c.beginPath();c.moveTo(x,y);
                for(let j=0;j<8;j++){ang+=(B()-.5)*.9;const d=30+B()*60*a;x+=Math.cos(ang)*d;y+=Math.sin(ang)*d;c.lineTo(x,y);}c.stroke();}}
            c.restore();}
          if(since>=0){const D=rng(12);c.save();c.globalCompositeOperation='lighter';
            for(let i=0;i<2;i++){const k=clamp((since-i*.12)/(.9+i*.3));if(k>0&&k<1){c.strokeStyle=rgba(i?s.iconColor:s.accent,1-k);c.lineWidth=40*(1-k);c.beginPath();c.arc(cx,cy,ease(k)*1500,0,Math.PI*2);c.stroke();}}
            for(let i=0;i<90;i++){const ang=D()*Math.PI*2,v=400+D()*1300,k=since*(1-Math.min(.6,since*.25)),life=1-clamp(since/(1+D()));
              if(life<=0)continue;c.fillStyle=rgba(i%2?s.accent:s.iconColor,life);c.fillRect(cx+Math.cos(ang)*v*k,cy+Math.sin(ang)*v*k,4+D()*5,4+D()*5);}
            c.restore();
            const box=titleBox(r),k=b<.35?2.4-1.5*(b/.35):.9+.1*ease((b-.35)/.65),pulse=.85+.15*Math.sin(t*6);
            c.save();c.translate(box.x,box.y);c.scale(box.k*k,box.k*k);c.globalAlpha=clamp(b*6);
            c.font=r.font(box.size);c.textAlign='center';c.textBaseline='middle';
            c.shadowColor=s.accent;c.shadowBlur=50*pulse;c.fillStyle=s.text;c.fillText(s.title,0,0);
            c.shadowBlur=0;c.lineWidth=3;c.strokeStyle=s.accent;c.strokeText(s.title,0,0);c.restore();
            subtitle(r,ease((b-.5)/.5),{upper:true,glow:s.accent,blur:18});
            const flash=Math.max(0,1-since/.3);if(flash>0){c.fillStyle=`rgba(255,255,255,${flash})`;c.fillRect(-50,-50,2020,1180);}}
          c.restore();vignette(c,.55);
        }}
    };
    class Renderer {
      constructor(canvas, settings = DEFAULTS) {
        this.canvas = canvas; this.ctx = canvas.getContext('2d');
        this.settings = normalize(settings); this.backgroundImage = null;
      }
      update(settings) { this.settings = normalize(settings); }
      font(size) { return `${this.settings.weight} ${size}px ${fonts[this.settings.font]}, sans-serif`; }
      draw(seconds) {
        const s = this.settings, c = this.ctx, canvas = this.canvas;
        c.save(); c.setTransform(1,0,0,1,0,0); c.clearRect(0,0,canvas.width,canvas.height);
        c.scale(canvas.width/1920, canvas.height/1080);
        if (!s.transparent) { c.fillStyle = s.background; c.fillRect(0,0,1920,1080); }
        if (this.backgroundImage) {
          const img = this.backgroundImage, k = Math.max(1920/img.width,1080/img.height);
          c.save(); c.globalAlpha = s.backgroundOpacity/100;
          c.drawImage(img,(1920-img.width*k)/2,(1080-img.height*k)/2,img.width*k,img.height*k); c.restore();
        }
        c.textBaseline = 'alphabetic'; c.lineJoin = 'round'; c.lineCap = 'round';
        const t = Math.max(0,Math.min(duration(s),Number(seconds)||0));
        if (s.template !== 'classic') { c.save(); TEMPLATES[s.template].draw(this,c,t); c.restore(); }
        else if (t < s.lead) this.icons(s.lead ? t/s.lead*1.64 : 1.64);
        else this.logo(t-s.lead);
        c.restore();
      }
      icons(t) {
        const s = this.settings, c = this.ctx, color = s.iconColor;
        c.save(); c.translate((s.x-50)*19.2,(s.y-44)*10.8); c.translate(960,500);
        c.scale(s.scale/100,s.scale/100); c.translate(-960,-500);
        c.fillStyle = color; c.strokeStyle = color; c.lineWidth = s.stroke;
        if (t < .57 && s.showRec) {
          const move = ease((t-.36)/.2);
          c.save(); c.globalAlpha = 1-clamp((t-.45)/.12);
          c.font = this.font(100); const tw = c.measureText(s.recText).width;
          const width = tw + (s.showDot ? 112 : 0), x = 960-width/2;
          c.translate(0,move*70);
          if (s.showDot && (t<.25 || t>.37)) { c.beginPath(); c.arc(x+39,493,39,0,Math.PI*2); c.fill(); }
          c.fillText(s.recText,x+(s.showDot?112:0),529); c.restore();
        }
        if (t >= .43 && t < 1.16 && s.showLaptop) {
          c.save(); c.globalAlpha = ease((t-.43)/.14);
          const collapse = clamp((t-1.01)/.15);
          const top = 346+(622-346)*collapse;
          if (collapse<1) { rounded(c,745,top,430,258*(1-collapse),7); c.stroke(); }
          c.beginPath(); c.moveTo(680,634); c.lineTo(1240,634); c.quadraticCurveTo(1235,658,1215,658);
          c.lineTo(705,658); c.quadraticCurveTo(685,658,680,634); c.fill();
          c.fillStyle = s.background;
          rounded(c,916,634,88,8,2); c.fill(); c.restore();
        }
        if (t >= .57 && t < 1.13 && s.showLaptop) {
          const rise = ease((t-.57)/.19), y = 634-145*rise;
          c.save(); c.beginPath(); c.rect(600,200,720,427); c.clip();
          c.beginPath(); c.arc(960,y,84,0,Math.PI*2); c.fill();
          if (t>.73) {
            if (s.transparent && !this.backgroundImage) c.globalCompositeOperation = 'destination-out';
            else c.fillStyle = s.background;
            const u = ease((t-.73)/.14); c.beginPath();
            c.moveTo(960,y-43*u); c.lineTo(900,y+18); c.lineTo(936,y+18);
            c.lineTo(936,y+88); c.lineTo(984,y+88); c.lineTo(984,y+18); c.lineTo(1020,y+18); c.closePath(); c.fill();
          }
          c.restore();
        }
        if (t>=1.05 && s.showPlay) {
          c.save(); const u=ease((t-1.05)/.15);
          c.globalAlpha = 1-clamp((t-1.57)/.06);
          c.lineWidth = s.stroke*(1-.72*ease((t-1.15)/.12));
          const r=84+36*u;
          c.beginPath(); c.arc(960,489,r,0,Math.PI*2); c.stroke();
          triangle(c,960,489,53,-Math.PI/2*(1-u));
          if (t>1.22) {
            const v=ease((t-1.22)/.13), x=1140-113*v, y=683-110*v;
            c.save(); c.translate(x,y); c.rotate(-.18); c.lineWidth=4;
            c.fillStyle=s.background; c.beginPath(); c.moveTo(0,0); c.lineTo(0,-68);
            c.lineTo(48,-22); c.lineTo(25,-20); c.lineTo(44,11); c.lineTo(29,20); c.lineTo(10,-12); c.closePath(); c.fill(); c.stroke();
            if (t>1.37 && t<1.46) { c.beginPath(); c.arc(0,-68,18,Math.PI,Math.PI*2); c.stroke(); }
            c.restore();
          }
          c.restore();
        }
        c.restore();
      }
      logo(t) {
        const s=this.settings,c=this.ctx;
        c.save(); c.font=this.font(s.fontSize);
        const titleWidth=c.measureText(s.title).width;
        const suffixSize=s.fontSize*.825;
        c.font=this.font(suffixSize);
        const boxWidth=s.suffix ? c.measureText(s.suffix).width+s.boxPadding*2 : 0;
        const gap=s.title && s.suffix ? 20 : 0;
        const width=titleWidth+gap+boxWidth;
        const scale=Math.min(s.scale/100,1740/Math.max(1,width));
        c.translate(s.x*19.2,s.y*10.8); c.scale(scale,scale);
        const x=-width/2, baseline=s.fontSize*.23;
        c.font=this.font(s.fontSize);
        let offset=0;
        const chars=Array.from(s.title);
        chars.forEach((ch,i)=>{
          const cw=c.measureText(ch).width;
          const start=i/Math.max(1,chars.length)*s.reveal*.4;
          const u=clamp((t-start)/(s.reveal*.16));
          if (u>0) {
            c.save(); c.translate(x+offset+cw/2,baseline); c.scale(Math.max(.015,Math.sin(u*Math.PI/2)),1);
            c.fillStyle=u<.32?s.accent:s.text; c.fillText(ch,-cw/2,0); c.restore();
          }
          // Prefix measurement preserves kerning and the position of the suffix.
          offset=c.measureText(chars.slice(0,i+1).join('')).width;
        });
        const u=clamp((t-s.reveal*.58)/(s.reveal*.42));
        if (s.suffix && u>0) {
          c.save(); const bh=s.fontSize*1.09;
          c.translate(x+titleWidth+gap+boxWidth/2,-s.fontSize*.15+16*(1-u));
          c.rotate(-s.angle*Math.PI/180*Math.pow(1-u,2));
          const z=.85+.15*ease(u); c.scale(z,z);
          c.fillStyle=s.accent; rounded(c,-boxWidth/2,-bh/2,boxWidth,bh,s.radius); c.fill();
          c.font=this.font(suffixSize); c.fillStyle=s.boxText; c.textAlign='center';
          c.fillText(s.suffix,0,suffixSize*.35); c.restore();
        }
        c.restore();
        if (s.showSubtitle && s.subtitle) {
          c.save(); c.fillStyle=s.subtitleColor; c.font=this.font(s.subtitleSize);
          const maxWidth=Math.min(1740,Math.max(width*scale,200));
          // Keep long subtitles inside the frame, including extra tracking.
          const raw=c.measureText(s.subtitle).width+Math.max(0,s.subtitle.length-1)*Math.max(0,s.subtitleSpacing);
          if (raw>maxWidth) c.font=this.font(s.subtitleSize*maxWidth/raw);
          tracked(c,s.subtitle,s.x*19.2-maxWidth/2,s.subtitleY*10.8,maxWidth,t,s.reveal*.13,s.reveal*.95,s.subtitleSpacing);
          c.restore();
        }
      }
    }
    const templates = Object.fromEntries(Object.entries(TEMPLATES).map(([id,t]) =>
      [id,{name:t.name,group:t.group,sound:t.sound,soundName:t.soundName,labels:t.labels||{}}]));
    return {DEFAULTS,normalize,duration,Renderer,fonts,templates,templateDefaults,orbitalTimeline};
  }
  root.StremeroIntro=createIntroRuntime();
  root.StremeroIntro.runtimeSource=createIntroRuntime.toString();
})(window);
