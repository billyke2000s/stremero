"""Check every page has the same top menu, in the same order, with its own tab marked. No browser needed."""
import pathlib, re

SITE = pathlib.Path(__file__).resolve().parent.parent / 'site'
# index.html marks its own tab in app.js, because Browse and Christmas are the same page.
PAGES = {'index.html': None, 'editor.html': 'editor.html', 'transitions.html': 'transitions.html',
         'intros.html': 'intros.html', 'pack.html': 'pack.html'}

menus = {}
for page, current in PAGES.items():
    html = (SITE / page).read_text(encoding='utf-8')
    header = re.search(r'<header class="topbar">(.*?)</header>', html, re.S)
    assert header, f'{page}: top menu is missing'
    marked = re.findall(r'<a [^>]*href="([^"]+)" aria-current="page"', header[1])
    assert marked == ([current] if current else []), f'{page}: wrong tab marked: {marked}'
    menus[page] = header[1].replace(' aria-current="page"', '').replace(' id="brand"', '')
    for shared in ('shell.css', 'topbar.js'):
        assert shared in html, f'{page}: does not load {shared}'
    styles = re.findall(r'<link rel="stylesheet" href="([^"?]+)', html)
    assert styles[-1] == 'shell.css', f'{page}: shell.css must be the last stylesheet'
for page, menu in menus.items():
    assert menu == menus['index.html'], f'{page}: menu is different from index.html'
print(f'Menu: the same on all {len(menus)} pages')
