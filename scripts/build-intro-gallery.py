"""Build the Intros gallery (site/intros.html) and its card pictures.

    python3 scripts/build-intro-gallery.py

Same layout as the Transitions gallery: category chips and one card per intro style.
A card opens intro-studio.html?style=<id>. Styles, names, groups and sounds come
from site/intro-renderer.js, so run this after adding or renaming a style.
Needs Python Playwright.
"""
import base64, functools, html, http.server, pathlib, threading
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parent.parent / 'site'
THUMBS = SITE / '_intros' / 'thumbs'
GROUPS = ['Movie', 'Cool', 'Classic']

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

def collect():
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f'http://127.0.0.1:{server.server_port}'
    styles = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={'width': 1280, 'height': 900})
            page.goto(origin + '/intro-studio.html')
            ids = page.evaluate('Object.keys(StremeroIntro.templates)')
            for sid in ids:
                page.evaluate('localStorage.clear()')
                page.goto(f'{origin}/intro-studio.html?style={sid}')
                page.wait_for_function(f"window.introStudio && introStudio.settings.template==='{sid}' && !document.querySelector('#download-html').disabled")
                info = page.evaluate("""() => {
                  const s=introStudio.settings,t=StremeroIntro.templates[s.template],d=StremeroIntro.duration(s);
                  introStudio.renderer.draw(d);
                  const c=document.createElement('canvas');c.width=640;c.height=360;c.getContext('2d').drawImage(introStudio.renderer.canvas||document.getElementById('intro-canvas'),0,0,640,360);
                  return {name:t.name,group:t.group,sound:t.soundName,duration:d,jpg:c.toDataURL('image/jpeg',.82)};
                }""")
                THUMBS.mkdir(parents=True, exist_ok=True)
                (THUMBS / f'{sid}.jpg').write_bytes(base64.b64decode(info.pop('jpg').split(',', 1)[1]))
                styles.append({'id': sid, **info})
            browser.close()
    finally:
        server.shutdown()
    return styles

def write(styles):
    order = {g: i for i, g in enumerate(GROUPS)}
    styles.sort(key=lambda s: order.get(s['group'], 99))
    cards = ''.join(
        f'<a class="card" href="intro-studio.html?style={s["id"]}" data-category="{html.escape(s["group"])}">'
        f'<div class="thumbnail"><img src="_intros/thumbs/{s["id"]}.jpg" alt="" loading="lazy" width="640" height="360">'
        f'<span class="tag">{html.escape(s["group"])} · {s["duration"]:.1f} seconds</span></div>'
        f'<h2>{html.escape(s["name"])}</h2><p>{html.escape(s["sound"])} · original sound</p></a>' for s in styles)
    chips = ''.join(f'<button class="chip" data-category="{g}" aria-pressed="{"true" if g == "All" else "false"}">{g}</button>' for g in ['All'] + GROUPS)
    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Intros — Stremero</title><meta name="description" content="Browse animated stream intros, put your name on one and download it for OBS or as a video.">'
            '<meta name="theme-color" content="#9146ff"><link rel="stylesheet" href="site.css"><link rel="stylesheet" href="transitions.css"></head><body>\n'
            '<header class="topbar"><a class="brand" href="index.html">Stremero</a><a class="browse" href="index.html">Browse</a>'
            '<a href="index.html?collection=christmas" class="browse christmas-link">Christmas</a><a class="browse editor-link" href="editor.html">✎ Editor</a>'
            '<a class="browse" href="transitions.html">Transitions</a><a class="browse" href="intros.html" aria-current="page">Intros</a></header>\n'
            '<main class="transition-gallery"><p class="eyebrow">MAKE AN ENTRANCE</p><h1>Intros</h1>'
            '<p class="intro">Pick an intro. Put your name on it. Download it for OBS or as a video.</p>\n'
            f'<div class="filters" role="group" aria-label="Intro categories">{chips}</div>\n'
            f'<div class="grid" id="intro-grid">{cards}</div>\n'
            '<p class="intro gallery-empty" id="intro-empty" hidden>No intros in this category yet.</p></main>'
            '<script src="transitions.js"></script></body></html>\n')
    (SITE / 'intros.html').write_text(page, encoding='utf-8')

if __name__ == '__main__':
    styles = collect()
    write(styles)
    print(f'intros.html: {len(styles)} intro styles')
