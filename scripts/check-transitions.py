"""Check the Transitions gallery, previews, downloads and every transition file.

For each transition: no script errors, sound embedded, fully covered at the cut point
and clear before it starts and after it ends.
"""
import asyncio, functools, http.server, json, pathlib, threading
from playwright.async_api import async_playwright

SITE = pathlib.Path(__file__).resolve().parent.parent / 'site'
ITEMS = json.loads((SITE / 'transitions-list.js').read_text(encoding='utf-8').split('=', 1)[1].rstrip(';\n'))

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

MIN_ALPHA = "(()=>{const c=document.querySelector('canvas'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let lo=255,hi=0;for(let i=3;i<d.length;i+=4){if(d[i]<lo)lo=d[i];if(d[i]>hi)hi=d[i]}return[lo,hi]})()"

async def check(origin):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
        page = await context.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))

        # Gallery and category filters
        await page.goto(origin + '/transitions.html')
        assert await page.locator('.card').count() == len(ITEMS)
        for cat in ('Movies', 'Games', 'And the rest'):
            await page.get_by_role('button', name=cat, exact=True).click()
            want = sum(1 for i in ITEMS if i['category'] == cat)
            assert await page.locator('.card:not([hidden])').count() == want, cat
            assert await page.locator('#transition-empty').is_visible() == (want == 0), cat
        await page.get_by_role('button', name='All', exact=True).click()
        assert await page.evaluate("[...document.images].every(i=>i.complete&&i.naturalWidth>0)"), 'missing thumbnail'

        # Bat spin preview: original audio plays, download is the clean file, ends transparent
        await page.locator('.card[href$="bat-spin"]').click()
        await page.wait_for_function("!document.getElementById('play-wipe').disabled")
        frame = next(f for f in page.frames if f.parent_frame and 'bat-spin' in f.url)
        assert await frame.evaluate("document.querySelector('audio').paused")
        await page.get_by_role('button', name='Play wipe', exact=True).click()
        await page.wait_for_timeout(250)
        assert await frame.evaluate("!document.querySelector('audio').paused && document.querySelector('audio').currentTime > 0")
        async with page.expect_download() as info:
            await page.get_by_role('link', name='Download WebM').click()
        download = await info.value
        assert download.suggested_filename == 'stremero-bat-spin.webm', download.suggested_filename
        assert pathlib.Path(await download.path()).read_bytes() == (SITE / '_transitions' / 'bat-spin.webm').read_bytes()
        async with page.expect_download() as info:
            await page.get_by_role('link', name='Download editable HTML').click()
        assert (await info.value).suggested_filename == 'stremero-bat-spin.html'
        await page.wait_for_timeout(2200)
        assert await frame.evaluate("document.querySelector('canvas').getContext('2d').getImageData(0,0,1,1).data[3]") == 0

        # A generated transition: preview plays with sound, download has the right name and finishes transparent
        await page.goto(origin + '/preview.html?transition=versus-slash')
        await page.wait_for_function("!document.getElementById('play-wipe').disabled")
        assert await page.locator('h1').inner_text() == 'Versus slash'
        frame = next(f for f in page.frames if f.parent_frame and 'versus-slash' in f.url)
        await page.get_by_role('button', name='Play wipe', exact=True).click()
        await page.wait_for_timeout(250)
        assert await frame.evaluate("!document.querySelector('audio').paused")
        async with page.expect_download() as info:
            await page.get_by_role('link', name='Download WebM').click()
        assert (await info.value).suggested_filename == 'stremero-versus-slash.webm'
        await page.wait_for_function("document.getElementById('transition-status').textContent.includes('transparent')", timeout=4000)
        await page.set_viewport_size({'width': 390, 'height': 844})
        assert not await page.evaluate('document.documentElement.scrollWidth > innerWidth')

        # Every transition file on its own (as OBS loads it)
        tpage = await context.new_page()
        tpage.on('pageerror', lambda e: errors.append(str(e)))
        await tpage.set_viewport_size({'width': 640, 'height': 360})
        for item in ITEMS:
            assert (SITE / '_transitions' / f"{item['slug']}.webm").stat().st_size > 0, item['slug']
            await tpage.goto(f"{origin}/_transitions/{item['slug']}.html?autoplay=0&mute=1")
            api = '(window.stremeroTransition||window.batTransition)'
            assert await tpage.evaluate(f'{api}.duration') == item['duration'], item['slug']
            assert await tpage.evaluate(f'{api}.transitionPoint') == item['cut'], item['slug']
            assert await tpage.evaluate("document.querySelector('audio').src.startsWith('data:audio/')"), item['slug']
            for ms, want in ((0, 'clear'), (item['cut'], 'covered'), (item['duration'], 'clear')):
                await tpage.evaluate(f'{api}.render({ms})')
                lo, hi = await tpage.evaluate(MIN_ALPHA)
                assert (lo == 255) if want == 'covered' else (hi == 0), f"{item['slug']} not {want} at {ms} ms ({lo}-{hi})"
        assert not errors, errors
        await browser.close()
        print(f'Transitions: gallery, {len(ITEMS)} files covered at the cut and clear at the ends, audio preview, downloads and mobile layout passed')

if __name__ == '__main__':
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        asyncio.run(check('http://127.0.0.1:' + str(server.server_port)))
    finally:
        server.shutdown()
