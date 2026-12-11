"""Render transparent WebP thumbnails of Gameplay and every extra scene.
Needs Python Playwright + Chromium. Run from the repo root, then node scripts/build-catalog.mjs:
    python3 scripts/build-scene-thumbs.py                 # all
    python3 scripts/build-scene-thumbs.py "Ink Turf"      # just these overlays
Fonts come from Google Fonts. If this machine can't reach them, set FONTSOURCE_DIR to a node_modules/@fontsource folder."""
import asyncio, json, os, re, sys, threading, functools, http.server, urllib.parse, io
from playwright.async_api import async_playwright
from PIL import Image

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
PORT = 8798
FS = os.environ.get('FONTSOURCE_DIR', '')

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def handle(self):
        try: super().handle()
        except (BrokenPipeError, ConnectionResetError): pass
def serve():
    http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory=SITE)).serve_forever()

def font_css(url):
    out = ''
    for fam in urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get('family', []):
        name, _, spec = fam.partition(':'); pkg = name.lower().replace(' ', '-')
        for w in re.findall(r'\d{3}', spec) or ['400']:
            f = f'{pkg}-latin-{w}-normal.woff2'
            if os.path.exists(os.path.join(FS, pkg, 'files', f)):
                out += f"@font-face{{font-family:'{name}';font-weight:{w};src:url(http://127.0.0.1:{PORT}/__f/{pkg}/{f})}}"
    return out

async def main(only):
    threading.Thread(target=serve, daemon=True).start()
    cat = json.loads(re.search(r'window.OVERLAYS=(.*);\s*$', open(os.path.join(SITE, 'catalog.js'), encoding='utf-8').read(), re.S).group(1))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE'))
        pg = await b.new_page(viewport={'width': 800, 'height': 700})
        if FS:
            async def route(r):
                u = r.request.url
                if 'fonts.googleapis.com' in u: await r.fulfill(status=200, content_type='text/css', body=font_css(u))
                elif '/__f/' in u:
                    pkg, f = u.split('/__f/')[1].split('/')
                    await r.fulfill(status=200, content_type='font/woff2', body=open(os.path.join(FS, pkg, 'files', f), 'rb').read())
                else: await r.continue_()
            await pg.route('**/*', route)
        await pg.add_init_script("try{localStorage.clear()}catch(e){}")
        n = 0
        for it in cat:
            if only and it['name'] not in only: continue
            for sc in [None, *it['scenes']]:
                q = urllib.parse.urlencode({'overlay': it['path'].rstrip('/'), 'scene': sc['id'] if sc else 'main'})
                await pg.goto(f'http://127.0.0.1:{PORT}/index.html?' + q, wait_until='domcontentloaded')
                await pg.add_style_tag(content='html,body,.player{background:transparent!important}.player{width:640px}.live-badge,.player-controls{display:none!important}')
                preview = pg.locator('#preview[srcdoc]')
                await preview.wait_for()
                fr = await (await preview.element_handle()).content_frame()
                await fr.wait_for_function("document.readyState !== 'loading' && !!document.body.firstElementChild")
                await fr.evaluate("""()=>{const s=document.createElement('style');s.textContent='html,body{background:transparent!important}[data-cam-hole]{outline:none!important}[data-cam-hole]::after{display:none!important}.sx,[class*="transition-layer"]{display:none!important}';document.head.appendChild(s);
                  const a=document.querySelector('#alert,#alert-box');if(a){a.classList.remove('hide');a.classList.add('show','visible');}}""")
                png = await preview.screenshot(omit_background=True, animations='disabled')
                im = Image.open(io.BytesIO(png)).convert('RGBA').resize((480, 270), Image.LANCZOS)
                folder = os.path.join(SITE, *it['path'].strip('/').split('/'))
                if sc:
                    folder = os.path.join(folder, 'scenes', sc['id'])
                im.save(os.path.join(folder, 'thumb.webp'), quality=85, method=4)
                n += 1
        await b.close()
    print(f'made {n} scene pictures')

asyncio.run(main(set(sys.argv[1:])))
