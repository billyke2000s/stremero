"""Check the pack counter, project migration and generated bundle with Chromium."""
import asyncio
import functools
import http.server
import io
import json
import os
import pathlib
import tempfile
import threading
import zipfile

from playwright.async_api import async_playwright

SITE = pathlib.Path(__file__).resolve().parents[1] / 'site'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


async def check(origin):
    async with async_playwright() as playwright:
        options = {'headless': True}
        if os.environ.get('CHROMIUM_EXECUTABLE'):
            options['executable_path'] = os.environ['CHROMIUM_EXECUTABLE']
        browser = await playwright.chromium.launch(**options)
        context = await browser.new_context(accept_downloads=True, viewport={'width': 1360, 'height': 900})
        await context.route('https://fonts.googleapis.com/**', lambda route: route.fulfill(body='', content_type='text/css'))
        page = await context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        await page.goto(origin + '/pack.html')
        heading = page.get_by_role('heading', name='Build a stream pack')
        assert await heading.is_visible()
        assert (await heading.bounding_box())['y'] >= (await page.locator('header').bounding_box())['height']
        assert await page.locator('#pack-order li').count() == 7
        assert await page.locator('#pack-intro').input_value() == 'orbital'
        assert await page.locator('#pack-transition').input_value() == 'galaxy-wipe'

        await page.get_by_role('button', name='Arcade Cabinet', exact=True).click()
        assert await page.locator('#pack-transition').input_value() == '8-bit-mosaic'
        assert await page.locator('#pack-intro').input_value() == 'cabinet'
        await page.get_by_role('button', name='Starship HUD', exact=True).click()
        await page.get_by_label('Channel name').fill('Channel <Test>')
        await page.locator('#pack-accent').evaluate("""element => {
          element.value='#33dd88';element.dispatchEvent(new Event('input',{bubbles:true}));
        }""")
        await page.get_by_label('Be right back').uncheck()

        async with page.expect_download() as pending:
            await page.get_by_role('button', name='Save project').click()
        saved = await (await pending.value).path()
        data = json.loads(saved.read_text())
        assert data['kind'] == 'pack'
        assert data['data']['title'] == 'Channel <Test>'
        assert 'brb' not in data['data']['scenes']
        await page.get_by_label('Channel name').fill('Changed')
        await page.locator('#pack-open-file').set_input_files(saved)
        await page.wait_for_function("document.querySelector('#pack-title').value === 'Channel <Test>'")
        assert await page.locator('#pack-accent').input_value() == '#33dd88'

        png = bytes.fromhex('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489'
                            '0000000b49444154789c636000020000050001a5f645400000000049454e44ae426082')
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            transition = root / 'old-transition.json'
            transition.write_text(json.dumps({
                'format': 'stremero-project', 'version': 1, 'kind': 'transition',
                'data': {'style': 'clock-wipe', 'sound': False},
            }))
            await page.locator('#pack-open-file').set_input_files(transition)
            await page.wait_for_function("document.querySelector('#pack-transition').value === 'clock-wipe'")
            assert not await page.locator('#pack-transition-sound').is_checked()
            image = root / 'background.png'
            image.write_bytes(png)
            await page.locator('#pack-upload').set_input_files(image)
            await page.wait_for_function("!document.querySelector('#pack-background').hidden")
            await page.get_by_label('OBS stinger').select_option('')

            async with page.expect_download(timeout=30000) as pending:
                await page.get_by_role('button', name='Download pack').click()
            export = await (await pending.value).path()
            with zipfile.ZipFile(io.BytesIO(export.read_bytes())) as bundle:
                assert bundle.testzip() is None
                names = set(bundle.namelist())
                assert {'START-HERE.txt', 'stream-pack.json', 'OBS Scenes/main.html',
                        'StreamElements/main/Fields.json', 'OBS Scenes/starting.html',
                        'Intro/intro.html', 'Assets/background.png'} <= names
                assert 'OBS Scenes/brb.html' not in names
                assert not any(name.startswith('Stinger/') for name in names)
                fields = json.loads(bundle.read('StreamElements/main/Fields.json'))
                assert fields['streamerName']['value'] == 'Channel <Test>'
                assert fields['c_accent']['value'] == '#33dd88'
                html = bundle.read('OBS Scenes/main.html').decode()
                assert 'Channel &lt;Test&gt;' in html
                assert 'data:image/png;base64,' in html
                assert 'Channel \\u003cTest>' in bundle.read('Intro/intro.html').decode()

            # Keep an editable stinger and exact setup directions even on browsers without WebCodecs.
            await page.evaluate("""() => {
                window.originalPackSupport = window.StremeroTransitionExport.supported;
                window.StremeroTransitionExport.supported = () => false;
            }""")
            await page.get_by_label('OBS stinger').select_option('galaxy-wipe')
            async with page.expect_download(timeout=30000) as pending:
                await page.get_by_role('button', name='Download pack').click()
            export = await (await pending.value).path()
            with zipfile.ZipFile(export) as bundle:
                assert 'Stinger/editable.html' in bundle.namelist()
                assert 'Stinger/stremero-transition.json' in bundle.namelist()
                assert '800 ms' in bundle.read('START-HERE.txt').decode()

            await page.evaluate("window.StremeroTransitionExport.supported = window.originalPackSupport")
            if await page.evaluate("window.StremeroTransitionExport.supported()"):
                await page.get_by_label('Include stinger sound').uncheck()
                async with page.expect_download(timeout=90000) as pending:
                    await page.get_by_role('button', name='Download pack').click()
                export = await (await pending.value).path()
                with zipfile.ZipFile(export) as bundle:
                    webm = bundle.read('Stinger/stinger.webm')
                    assert webm.startswith(bytes.fromhex('1a45dfa3')) and len(webm) > 1000

        await page.set_viewport_size({'width': 390, 'height': 844})
        await page.evaluate('window.scrollTo(0, 0)')
        assert not await page.evaluate('document.documentElement.scrollWidth > innerWidth')
        assert (await heading.bounding_box())['y'] >= (await page.locator('header').bounding_box())['height']
        assert not errors, errors
        await browser.close()


if __name__ == '__main__':
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        asyncio.run(check(f'http://127.0.0.1:{server.server_port}'))
        print('Packs: counter, saved project, legacy imports, branded ZIP, stinger fallback and phone layout passed')
    finally:
        server.shutdown()
