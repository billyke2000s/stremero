"""Regression test for the personalised StreamElements copy and pack export."""
import asyncio
import functools
import http.server
import os
from pathlib import Path
import threading
from urllib.parse import urlencode
import json

from playwright.async_api import async_playwright

SITE = Path(__file__).resolve().parents[1] / 'site'
NAME = 'Test_Streamer-42'


async def check_widget(browser, html, js, fields):
    assert fields['streamerName']['value'] == NAME
    assert NAME in js
    widget = await browser.new_page()
    try:
        await widget.set_content(html)
        await widget.add_script_tag(content=js)
        names = widget.locator('[data-field="name"]')
        assert await names.count() > 0
        assert set(await names.all_text_contents()) == {NAME}
        for value, expected in [(None, NAME), ('Your cool name', NAME), ('AnotherName', 'AnotherName')]:
            await widget.evaluate('''value => {
                const fieldData = value === null ? {} : {streamerName: value};
                dispatchEvent(new CustomEvent('onWidgetLoad', {detail:{fieldData,session:{data:{}},currency:{code:'USD'}}}));
            }''', value)
            assert set(await names.all_text_contents()) == {expected}, f'Runtime name did not survive {value!r}'
    finally:
        await widget.close()


async def check_copy(browser, page, button):
    await page.locator(button).click()
    outputs = {}
    for label in ('HTML', 'JavaScript', 'Fields'):
        area = page.get_by_role('textbox', name=f'{label} code')
        await page.get_by_role('button', name=f'Copy {label}', exact=True).click()
        outputs[label] = await page.evaluate('window.copiedText')
        assert outputs[label] == await area.input_value(), f'{label} clipboard differs from export'
    await check_widget(browser, outputs['HTML'], outputs['JavaScript'], json.loads(outputs['Fields']))
    await page.locator('#close-code').click()


async def main(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE'))
        context = await browser.new_context(viewport={'width': 1600, 'height': 1000})
        await context.add_init_script('''Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: async value => {window.copiedText = value;}
        }});''')
        page = await context.new_page()
        await page.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(status=200, body=''))
        for overlay, scene in [('Originals/Bodycam', 'main'), ('Basic/Clean Slate', 'starting')]:
            query = urlencode({'overlay': overlay, 'scene': scene})
            await page.goto(f'{url}/index.html?{query}')
            await page.locator('#use-overlay').wait_for()
            await page.wait_for_function('!document.querySelector("#use-overlay").disabled')
            await page.locator('#name-input').fill(NAME)
            await check_copy(browser, page, '#use-overlay')
        await page.locator('#open-editor').click()
        await page.wait_for_function('typeof design !== "undefined" && design && design.scene === "starting"')
        await check_copy(browser, page, '#copy')
        await page.goto(f'{url}/pack.html')
        files = await page.evaluate('''async name => {
            const overlay = OVERLAYS.find(o => o.name === 'Clean Slate');
            return StremeroPackAssets.sceneFiles(overlay, overlay.scenes.find(s => s.id === 'starting'), {title:name, accent:'#ff00aa'});
        }''', NAME)
        await check_widget(browser, files['html'], files['js'], files['fields'])
        await browser.close()


if __name__ == '__main__':
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        asyncio.run(main(f'http://127.0.0.1:{server.server_port}'))
        print('StreamElements username export passed for gallery, editor and pack')
    finally:
        server.shutdown()
