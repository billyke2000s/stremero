"""Check the Transitions gallery, previews, downloads and every transition file.

For each transition: no script errors, sound embedded, fully covered at the cut point
and clear before it starts and after it ends.
"""
import asyncio, functools, http.server, json, os, pathlib, threading
from playwright.async_api import async_playwright

SITE = pathlib.Path(__file__).resolve().parent.parent / 'site'
ITEMS = json.loads((SITE / 'transitions-list.js').read_text(encoding='utf-8').split('=', 1)[1].rstrip(';\n'))

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

MIN_ALPHA = "(()=>{const c=document.querySelector('canvas'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let lo=255,hi=0;for(let i=3;i<d.length;i+=4){if(d[i]<lo)lo=d[i];if(d[i]>hi)hi=d[i]}return[lo,hi]})()"

# How much of the last visible row shows in a picker (0 to 1), or null if every row fits.
CUT_ROW = """() => {
  const grid = document.querySelector('.scrollable-styles');
  if (grid.scrollHeight <= grid.clientHeight + 1) return null;
  const bottom = grid.getBoundingClientRect().bottom;
  const rows = [...grid.children].map(card => card.getBoundingClientRect()).filter(row => row.height && row.top < bottom);
  const last = rows[rows.length - 1];
  return Math.min(1, (bottom - last.top) / last.height);
}"""

async def check(origin):
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE'))
        context = await browser.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
        page = await context.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))

        await page.goto(origin + '/transitions.html')
        assert await page.locator('.template-card').count() == len(ITEMS)
        for cat in dict.fromkeys(item['category'] for item in ITEMS):
            await page.get_by_role('button', name=cat, exact=True).click()
            want = sum(1 for i in ITEMS if i['category'] == cat)
            assert await page.locator('.template-card:not([hidden])').count() == want, cat
        await page.get_by_role('button', name='All', exact=True).click()
        grid = page.locator('#transition-grid')
        await grid.evaluate("grid => grid.scrollTop = 50")
        assert await grid.evaluate("grid => grid.scrollTop") > 0

        # A picker that scrolls must cut a row part-way, never end on a row edge.
        for name in ('transitions', 'intros'):
            await page.goto(f'{origin}/{name}.html')
            await page.locator('.template-card').first.wait_for()
            for width, height in ((360, 700), (412, 780), (412, 915), (768, 1024), (1280, 720), (1366, 768), (1920, 1080)):
                await page.set_viewport_size({'width': width, 'height': height})
                await page.wait_for_timeout(100)
                shown = await page.evaluate(CUT_ROW)
                assert shown is None or 0.15 <= shown <= 0.6, f'{name} at {width}x{height}: {shown} of the last row shows'
        await page.set_viewport_size({'width': 1280, 'height': 900})

        # Old links still open the chosen style in the workspace.
        await page.goto(origin + '/preview.html?transition=bat-spin')
        await page.locator('#download-transition:enabled').wait_for()
        assert await page.locator('#transition-name').inner_text() == 'Bat spin'
        frame = next(f for f in page.frames if f.parent_frame and 'bat-spin' in f.url)
        await page.get_by_role('button', name='Play wipe', exact=True).click()
        await page.wait_for_timeout(250)
        assert await frame.evaluate("!document.querySelector('audio').paused")
        requests = []
        page.on('request', lambda request: requests.append(request.url))
        # Encoding runs on the CPU here, so allow for slow machines.
        async with page.expect_download(timeout=120000) as info:
            await page.get_by_role('button', name='Download WebM').click()
        video = await info.value
        assert video.suggested_filename == 'stremero-bat-spin.webm'
        assert pathlib.Path(await video.path()).read_bytes().startswith(bytes.fromhex('1a45dfa3'))
        assert not any(url.endswith('.webm') for url in requests), 'Video should be encoded locally'
        async with page.expect_download() as info:
            await page.get_by_role('link', name='Download editable HTML').click()
        html = await info.value
        assert html.suggested_filename == 'stremero-bat-spin.html'
        assert pathlib.Path(await html.path()).read_bytes() == (SITE / '_transitions' / 'bat-spin.html').read_bytes()

        await page.locator('#transition-sound').uncheck()
        async with page.expect_download() as info:
            await page.get_by_role('button', name='Save project').click()
        project = await (await info.value).path()
        await page.locator('.template-card').filter(has_text='Versus slash').click()
        await page.locator('#transition-sound').check()
        await page.locator('#load-project').set_input_files(project)
        await page.get_by_text('Project opened.').wait_for()
        assert await page.locator('#transition-name').inner_text() == 'Bat spin'
        assert not await page.locator('#transition-sound').is_checked()

        await page.set_viewport_size({'width': 390, 'height': 844})
        assert not await page.evaluate('document.documentElement.scrollWidth > innerWidth')

        # Every transition file on its own (as OBS loads it)
        tpage = await context.new_page()
        tpage.on('pageerror', lambda e: errors.append(str(e)))
        await tpage.set_viewport_size({'width': 640, 'height': 360})
        for item in ITEMS:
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
        print(f'Transitions: browser WebM export, editable HTML, project round-trip, picker scroll, mobile layout and {len(ITEMS)} renderer checks passed')

if __name__ == '__main__':
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        asyncio.run(check('http://127.0.0.1:' + str(server.server_port)))
    finally:
        server.shutdown()
