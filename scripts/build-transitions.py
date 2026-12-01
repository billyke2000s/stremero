"""Build the stream transitions in site/_transitions/ and the Transitions gallery.

    python3 scripts/build-transitions.py            # HTML files, gallery, manifest
    python3 scripts/build-transitions.py --thumbs   # also remake the gallery pictures (needs Python Playwright)

Definitions live in scripts/transition_defs.py. Each transition becomes ONE
self-contained HTML file (renderer + synthesised MP3 inside) that viewers download
and add to OBS as a local Browser Source. Needs numpy and ffmpeg (libmp3lame).
"""
import base64, html, json, pathlib, subprocess, sys, tempfile, wave
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from transition_defs import TRANSITIONS, HANDMADE

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
OUT = SITE / '_transitions'
SR = 32000

# ------------------------------------------------------------------ sound synthesis
def secs(d):
    return np.arange(int(SR * d)) / SR

def osc(freq, d, wave_='sine'):
    n = int(SR * d)
    f = np.broadcast_to(np.asarray(freq, float), (n,)) if np.ndim(freq) == 0 else np.interp(np.arange(n), np.linspace(0, n - 1, len(freq)), freq)
    ph = 2 * np.pi * np.cumsum(f) / SR
    if wave_ == 'square': return np.sign(np.sin(ph)) * .6
    if wave_ == 'saw': return ((ph / np.pi) % 2 - 1) * .7
    if wave_ == 'tri': return 2 / np.pi * np.arcsin(np.sin(ph))
    return np.sin(ph)

def env(n, attack=.005, release=None, curve=4.0):
    e = np.ones(n)
    a = max(1, int(SR * attack)); e[:a] = np.linspace(0, 1, a)
    if release is None:
        e *= np.exp(-curve * np.linspace(0, 1, n))
    else:
        r = max(1, int(SR * release)); e[-r:] *= np.linspace(1, 0, r) ** 2
    return e

def bandnoise(d, f0, f1, q=1.2, seed=1, shape=None):
    """White noise through a state-variable band-pass sweeping f0 -> f1."""
    rng = np.random.default_rng(seed); n = int(SR * d); x = rng.standard_normal(n)
    fc = np.interp(np.arange(n), [0, n - 1], [f0, f1]) if shape is None else shape(np.linspace(0, 1, n))
    # Topology-preserving SVF: stable at every cutoff (the plain Chamberlin form blows up above ~SR/6).
    g = np.tan(np.pi * np.clip(fc, 20, SR * .45) / SR); k = 1 / q
    a1 = 1 / (1 + g * (g + k)); a2 = g * a1; a3 = g * a2
    s1 = s2 = 0.0; out = np.empty(n)
    for i in range(n):
        v3 = x[i] - s2; v1 = a1[i] * s1 + a2[i] * v3; v2 = s2 + a2[i] * s1 + a3[i] * v3
        s1 = 2 * v1 - s1; s2 = 2 * v2 - s2; out[i] = v1
    return out / (np.abs(out).max() + 1e-9)

def boom(d=.6, f0=110, f1=38):
    n = int(SR * d); return osc(np.geomspace(f0, f1, n), d) * env(n, .002, curve=5)

class Mix:
    def __init__(self, ms): self.buf = np.zeros(int(SR * ms / 1000))
    def add(self, sig, at_ms, gain=1.0):
        i = int(SR * at_ms / 1000); j = min(len(self.buf), i + len(sig))
        if j > i: self.buf[i:j] += sig[:j - i] * gain
        return self

def whoosh(d, f0, f1, seed, peak=.6):
    n = int(SR * d); t = np.linspace(0, 1, n)
    return bandnoise(d, f0, f1, 1.4, seed) * np.sin(np.pi * t) ** 1.5 * np.interp(t, [0, peak, 1], [.2, 1, .2])

def tone(f, d, wave_='sine', attack=.004, curve=4.0):
    n = int(SR * d); return osc(f, d, wave_) * env(n, attack, curve=curve)

def glide(f0, f1, d, wave_='sine', vib=0.0):
    t = secs(d); f = np.geomspace(f0, f1, len(t)) * (1 + vib * np.sin(2 * np.pi * 6 * t))
    return osc(f, d, wave_) * env(len(t), .02, release=.05)

def crackle(d, density, seed):
    rng = np.random.default_rng(seed); n = int(SR * d); x = np.zeros(n)
    idx = rng.integers(0, n, int(density * d)); x[idx] = rng.uniform(-1, 1, len(idx))
    k = np.exp(-np.arange(60) / 8); return np.convolve(x, k)[:n]

def recipe(name, D):
    m = Mix(D)
    if name == 'galaxy':
        m.add(whoosh(.75, 200, 2400, 1), 0, .8).add(whoosh(.75, 2400, 300, 2), 820, .7).add(boom(1.2, 60, 35) * .5, 300, .6)
    elif name == 'clock':
        m.add(whoosh(.8, 300, 3000, 3), 0, .6).add(whoosh(.8, 3000, 300, 4), 980, .6)
        for k in range(12): m.add(tone(2400, .03), 70 * k, .12).add(tone(1800, .03), 1000 + 66 * k, .12)
    elif name == 'iris':
        m.add(glide(1700, 480, .62, vib=.012), 0, .5).add(tone(220, .12, 'tri', curve=9) + bandnoise(.12, 900, 300, 2, 5) * env(int(SR * .12), .001, curve=12), 880, .7)
        m.add(glide(480, 1700, .62, vib=.012), 1150, .5)
    elif name == 'leader':
        rng = np.random.default_rng(6)
        for k in range(int(D / 41.7)): m.add(bandnoise(.012, 1800, 900, 2, 10 + k) * env(int(SR * .012), .001, curve=8), k * 41.7, .07 + .03 * rng.random())
        m.add(bandnoise(D / 1000, 150, 150, .7, 7) * .05, 0)
        for at in (100, 1000, 1900): m.add(tone(1000, .1, curve=1.5), at, .45)
    elif name == 'rain':
        m.add(whoosh(1.0, 150, 1200, 8), 0, .5).add(whoosh(.9, 1200, 150, 9), 1100, .45)
        rng = np.random.default_rng(10)
        for k in range(34): m.add(tone(rng.choice([1320, 1760, 2093, 2637, 3136]), .05, 'tri', curve=7), rng.uniform(0, D - 80), .14)
    elif name == 'star':
        m.add(whoosh(.75, 400, 5000, 11), 0, .4).add(whoosh(.7, 5000, 600, 12), 880, .35)
        for k, f in enumerate([1047, 1319, 1568, 2093, 2637, 3136]):
            m.add(tone(f, .7, curve=5), 60 + k * 85, .16).add(tone(f * 2.01, .5, curve=7), 60 + k * 85, .05).add(tone(f, .6, curve=5), 900 + k * 70, .12)
    elif name == 'vhs':
        t = secs(D / 1000); flutter = 1 + .03 * np.sin(2 * np.pi * 7 * t)
        m.add(tone(90, .09, 'square', curve=10), 0, .25)
        whir = osc(1500 * flutter, D / 1000, 'saw') * .08 + bandnoise(D / 1000, 3000, 3000, .8, 13) * .25
        m.add(whir * np.interp(t, [0, .1, 1.4, 1.75, D / 1000], [0, 1, 1, 0, 0]), 0)
        m.add(tone(70, .08, 'square', curve=10), 1100, .25).add(tone(2000, .04, curve=9), 1120, .2)
    elif name == 'burn':
        m.add(crackle(D / 1000, 260, 14) * .5, 0).add(whoosh(.9, 100, 900, 15), 0, .7).add(whoosh(.9, 900, 120, 16), 980, .6)
        m.add(bandnoise(D / 1000, 90, 90, .7, 17) * .25 * np.sin(np.pi * np.linspace(0, 1, int(SR * D / 1000))), 0)
    elif name == 'speed':
        m.add(whoosh(.6, 300, 6000, 18, .9), 0, .8).add(tone(1500, .25, curve=6), 600, .5).add(boom(.3, 300, 120), 600, .3).add(whoosh(.6, 6000, 400, 19, .1), 760, .6)
    elif name == 'encounter':
        notes = [1319, 1175, 1319, 1175, 1319, 1047, 1175, 988, 1047, 880, 988, 784, 880, 1047, 1319, 1568]
        for k, f in enumerate(notes): m.add(tone(f, .06, 'square', curve=3), k * 55, .18)
        m.add(glide(220, 1760, .9, 'square'), 950, .08)
    elif name == 'shatter':
        m.add(whoosh(.85, 120, 3500, 20, .95), 0, .7).add(tone(3000, .15, curve=8), 100, .15)
        rng = np.random.default_rng(21)
        crash = bandnoise(1.0, 7000, 2500, .6, 22) * env(int(SR), .001, curve=6) * .8
        m.add(crash, 960, .7)
        for _ in range(26): m.add(tone(rng.uniform(2500, 9000), rng.uniform(.15, .6), curve=8), 960 + rng.uniform(0, 500), .09)
        m.add(boom(.5, 120, 50), 960, .6)
    elif name == 'mosaic':
        for k in range(14): m.add(tone(262 * 2 ** (k / 7), .045, 'square', curve=4), k * 50, .16)
        for k in range(14): m.add(tone(262 * 2 ** ((13 - k) / 7), .045, 'square', curve=4), 960 + k * 48, .14)
    elif name == 'boss':
        m.add(boom(.5, 90, 40), 470, .9).add(bandnoise(.15, 2000, 400, 1, 23) * env(int(SR * .15), .001, curve=8), 470, .4)
        for k in range(6): m.add(tone(880 if k % 2 == 0 else 660, .18, 'square', curve=.5), 560 + k * 190, .16)
        m.add(whoosh(.5, 400, 100, 24), 1750, .5)
    elif name == 'versus':
        m.add(whoosh(.22, 1500, 7000, 25, .2), 0, .7).add(whoosh(.3, 300, 2000, 26, .9), 220, .5)
        m.add(boom(.9, 140, 35), 520, 1.0).add(bandnoise(.25, 3000, 500, .8, 27) * env(int(SR * .25), .001, curve=7), 520, .5)
        m.add(whoosh(.4, 2000, 300, 28, .3), 1100, .6)
    elif name == 'phantom':
        for k in range(5): m.add(whoosh(.18, 800, 6000, 30 + k, .5), k * 70, .45)
        stab = sum(tone(f, .5, 'saw', .002, curve=5) for f in (311, 466, 622, 784)) * .3
        m.add(stab, 420, .6).add(boom(.3, 200, 60), 420, .5)
        for k in range(5): m.add(whoosh(.2, 6000, 600, 40 + k, .3), 950 + k * 60, .4)
    elif name == 'respawn':
        t = secs(.95); m.add(osc(np.geomspace(110, 880, len(t)), .95, 'saw') * env(len(t), .05, release=.15) * .3, 0)
        for k in range(8): m.add(tone(1760 if k % 2 else 2349, .05, curve=6), 600 + k * 70, .15)
        m.add(tone(1175, .2, 'tri', curve=3), 1240, .3).add(whoosh(.7, 2000, 200, 41), 1150, .4)
    else:
        raise ValueError(name)
    b = m.buf; fade = int(SR * .03); b[-fade:] *= np.linspace(1, 0, fade)
    # Similar loudness across transitions (~0.12 RMS), never above -1 dBFS.
    return b * min(.89 / (np.abs(b).max() + 1e-9), .12 / (np.sqrt((b ** 2).mean()) + 1e-9))

def mp3(samples):
    with tempfile.TemporaryDirectory() as tmp:
        wav = pathlib.Path(tmp) / 'a.wav'
        with wave.open(str(wav), 'wb') as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
            f.writeframes((np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes())
        out = pathlib.Path(tmp) / 'a.mp3'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(wav), '-c:a', 'libmp3lame', '-b:a', '96k', '-ar', '32000', str(out)], check=True)
        return out.read_bytes()

# ------------------------------------------------------------------ transition file
TEMPLATE = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__NAME__ • Stremero transition</title>
<!-- Stremero stream transition. OBS: Browser Source, tick Local file, pick this file, 1920x1080,
     enable "Refresh browser when scene becomes active" and "Control audio via OBS". -->
<style>html,body{margin:0;width:100%;height:100%;overflow:hidden;background:transparent!important}canvas{display:block;width:100%;height:100%}</style>
<audio id="transition-audio" preload="auto" src="data:audio/mpeg;base64,__AUDIO__"></audio>
<canvas id="wipe" aria-label="__NAME__ transition"></canvas>
<script>
'use strict';
const DURATION=__DURATION__,CUT=__CUT__;
const canvas=document.getElementById('wipe'),ctx=canvas.getContext('2d',{alpha:true});
const params=new URLSearchParams(location.search);
let W=1,H=1,running=false,raf=0,start=0,cutSent=false,audioState='ready',runId=0,still=0;
const clamp=x=>Math.max(0,Math.min(1,x)),lerp=(a,b,t)=>a+(b-a)*t,ease=x=>{x=clamp(x);return x*x*(3-2*x)};
const easeIn=x=>{x=clamp(x);return x*x*x},easeOut=x=>{x=clamp(x);return 1-(1-x)**3},easeInOut=x=>{x=clamp(x);return x<.5?4*x*x*x:1-(-2*x+2)**3/2};
const phase=(ms,a,b)=>clamp((ms-a)/(b-a));
function seeded(seed){return()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const rand=seeded(__SEED__);
function layer(paint){const cv=document.createElement('canvas');let key='';return()=>{const k=W+'x'+H;if(k!==key){cv.width=W;cv.height=H;paint(cv.getContext('2d'),W,H);key=k}return cv}}
// ---- __NAME__
__SETUP__
function paint(c,w,h,ms){
__DRAW__
}
// ---- shared engine
function draw(ms){ctx.setTransform(1,0,0,1,0,0);ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over';ctx.shadowBlur=0;ctx.clearRect(0,0,W,H);if(!(ms>0&&ms<DURATION))return;ctx.save();paint(ctx,W,H,ms);ctx.restore()}
function resize(){W=canvas.width=Math.max(1,innerWidth);H=canvas.height=Math.max(1,innerHeight);if(!running)draw(still)}
addEventListener('resize',resize);resize();
const sound=document.getElementById('transition-audio');sound.volume=.9;
async function playAudio(){const id=runId;try{await sound.play();if(id===runId)audioState='playing'}catch(e){if(id===runId)audioState='blocked: '+e.name}}
function stop(){runId++;cancelAnimationFrame(raf);running=false;sound.pause();try{sound.currentTime=0}catch(e){}audioState='stopped';still=0;draw(0)}
function play(){stop();running=true;cutSent=false;start=performance.now();if(params.get('mute')!=='1')playAudio();
 function tick(now){const ms=now-start;draw(ms);
  if(ms>=CUT&&!cutSent){cutSent=true;dispatchEvent(new CustomEvent('stremeroTransitionCut',{detail:{time:CUT}}))}
  if(ms<DURATION)raf=requestAnimationFrame(tick);else{running=false;draw(0);dispatchEvent(new Event('stremeroTransitionEnd'))}}
 raf=requestAnimationFrame(tick)}
function render(ms){if(running)stop();still=ms;draw(ms)}
// Play on file open and whenever OBS activates the source or switches scene.
let sourceActive=null,sceneName=null,lastAuto=-Infinity;
function autoPlay(){const now=performance.now();if(now-lastAuto<250||(running&&now-start<500))return;lastAuto=now;play()}
addEventListener('obsSourceActiveChanged',e=>{const a=e.detail?.active;if(typeof a!=='boolean')return;sourceActive=a;if(!a)stop();else autoPlay()});
addEventListener('obsSceneChanged',e=>{const n=e.detail?.name;if(typeof n!=='string')return;const changed=n!==sceneName;sceneName=n;if(changed&&sourceActive!==false)autoPlay()});
if(window.obsstudio?.getCurrentScene){try{window.obsstudio.getCurrentScene(s=>{if(sceneName===null&&typeof s?.name==='string')sceneName=s.name})}catch(e){}}
window.stremeroTransition={play,stop,render,duration:DURATION,transitionPoint:CUT,get audioState(){return audioState}};
if(params.get('autoplay')!=='0')autoPlay();
</script>
</html>
"""

def build_file(t, seed):
    audio = base64.b64encode(mp3(recipe(t['sound'], t['duration']))).decode()
    page = TEMPLATE
    for k, v in {'__NAME__': html.escape(t['name']), '__DURATION__': str(t['duration']), '__CUT__': str(t['cut']),
                 '__SEED__': str(seed), '__SETUP__': t['setup'].strip(), '__DRAW__': t['draw'].strip(), '__AUDIO__': audio}.items():
        page = page.replace(k, v)
    (OUT / f"{t['slug']}.html").write_text(page, encoding='utf-8')

# ------------------------------------------------------------------ gallery + manifest
CATEGORIES = ['Movies', 'Games', 'And the rest']

def entries():
    items = [dict(h) for h in HANDMADE]
    for t in TRANSITIONS:
        items.append({k: t[k] for k in ('slug', 'name', 'category', 'duration', 'cut', 'still', 'blurb', 'description')} | {'audio': 'Original synthesised sound'})
    order = {c: i for i, c in enumerate(CATEGORIES)}
    return sorted(items, key=lambda e: order[e['category']])

def gallery(items):
    cards = []
    for e in items:
        cards.append(
            f'<a class="card" href="preview.html?transition={e["slug"]}" data-category="{html.escape(e["category"])}">'
            f'<div class="thumbnail"><img src="_transitions/thumbs/{e["slug"]}.jpg" alt="" loading="lazy" width="640" height="360">'
            f'<span class="tag">{html.escape(e["category"])} · {e["duration"] / 1000:.1f} seconds</span></div>'
            f'<h2>{html.escape(e["name"])}</h2><p>{html.escape(e["blurb"])}</p></a>')
    chips = ''.join(f'<button class="chip" data-category="{c}" aria-pressed="{"true" if c == "All" else "false"}">{c}</button>' for c in ['All'] + CATEGORIES)
    page = (SITE / 'transitions.html').read_text(encoding='utf-8')
    head, rest = page.split('<div class="filters"', 1)
    tail = rest.split('<p class="intro gallery-empty" id="transition-empty"', 1)[1]
    page = (head + '<div class="filters" role="group" aria-label="Transition categories">' + chips + '</div>\n'
            '<div class="grid" id="transition-grid">' + ''.join(cards) + '</div>\n<p class="intro gallery-empty" id="transition-empty"' + tail)
    page = page.replace('copy a clean link to OBS', 'download it for OBS').replace('Copy its clean link to OBS.', 'Download it and add it to OBS.')
    (SITE / 'transitions.html').write_text(page, encoding='utf-8')
    (SITE / 'transitions-list.js').write_text('// Made by scripts/build-transitions.py. Do not edit by hand.\nwindow.STREMERO_TRANSITIONS='
                                             + json.dumps(items, ensure_ascii=False) + ';\n', encoding='utf-8')

def thumbs(items):
    import functools, http.server, threading
    from playwright.sync_api import sync_playwright
    (OUT / 'thumbs').mkdir(exist_ok=True)
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(); page = browser.new_page(viewport={'width': 640, 'height': 360})
            for e in items:
                page.goto(f'http://127.0.0.1:{server.server_port}/_transitions/{e["slug"]}.html?autoplay=0')
                page.add_style_tag(content='html{background:#1b1b22!important}')
                page.evaluate(f'(window.stremeroTransition||window.batTransition).render({e["still"]})')
                page.wait_for_timeout(60)
                page.screenshot(path=str(OUT / 'thumbs' / f'{e["slug"]}.jpg'), type='jpeg', quality=82)
            browser.close()
    finally:
        server.shutdown()

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for i, t in enumerate(TRANSITIONS):
        build_file(t, 1000 + i * 17)
        print('built', t['slug'])
    items = entries(); gallery(items)
    if '--thumbs' in sys.argv:
        thumbs(items); print('thumbnails made')
    print(f'{len(items)} transitions in the gallery')
