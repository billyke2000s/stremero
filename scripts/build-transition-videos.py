"""Render the shipped HTML transitions to 1080p WebM stingers with alpha and audio."""
import argparse
import base64
import functools
import http.server
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import threading

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1] / 'site'
OUT = SITE / '_transitions'
FPS = 60
WIDTH, HEIGHT = 1920, 1080


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_alpha(video, cut_frame, last_frame):
    # FFmpeg's libvpx decoder exposes the VP9 alpha plane.
    selected = f"select='eq(n,0)+eq(n,{cut_frame})+eq(n,{last_frame})',alphaextract,scale=16:9:flags=area"
    frames = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-threads', '4', '-c:v', 'libvpx-vp9', '-i', str(video),
        '-an', '-vf', selected, '-fps_mode', 'passthrough', '-threads', '1', '-f', 'rawvideo', '-',
    ])
    pixels = 16 * 9
    if (len(frames) != 3 * pixels or max(frames[:pixels]) > 8
            or min(frames[pixels:2 * pixels]) < 247 or max(frames[2 * pixels:]) > 8):
        raise ValueError(f'{video.name}: encoded alpha failed at the start, cut, or end')


def encode(page, origin, item):
    slug = item['slug']
    last_frame = math.ceil(item['duration'] * FPS / 1000)
    cut_frame = item['cut'] * FPS // 1000
    page.goto(f'{origin}/_transitions/{slug}.html?autoplay=0')
    source = page.locator('audio').evaluate('audio => ({ src: audio.src, volume: audio.volume })')
    with tempfile.TemporaryDirectory(dir=OUT) as directory:
        audio = Path(directory) / 'sound.mp3'
        audio.write_bytes(base64.b64decode(source['src'].split(',', 1)[1]))
        video = Path(directory) / f'{slug}.webm'
        command = [
            'ffmpeg', '-v', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'png',
            '-threads', '2', '-i', 'pipe:0', '-i', str(audio),
            '-af', f"volume={source['volume']},apad", '-shortest',
            '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-deadline', 'good', '-cpu-used', '6',
            '-row-mt', '1', '-threads', '4', '-auto-alt-ref', '0', '-b:v', '0', '-crf', '26',
            '-force_key_frames', f'{cut_frame / FPS:.8f},{last_frame / FPS:.8f}',
            '-c:a', 'libopus', '-b:a', '96k', str(video),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            try:
                for frame in range(last_frame + 1):
                    ms = item['cut'] if frame == cut_frame else frame * 1000 / FPS
                    png = page.evaluate("""ms => {
                        (window.stremeroTransition || window.batTransition).render(ms);
                        return document.getElementById('wipe').toDataURL('image/png').split(',')[1];
                    }""", ms)
                    encoder.stdin.write(base64.b64decode(png))
            finally:
                encoder.stdin.close()
            if encoder.wait():
                raise subprocess.CalledProcessError(encoder.returncode, command)
        check_alpha(video, cut_frame, last_frame)
        video.replace(OUT / video.name)
    print(f'Built {slug}.webm', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('slugs', nargs='*', help='Render only the given transitions')
    args = parser.parse_args()
    manifest = (SITE / 'transitions-list.js').read_text(encoding='utf-8')
    items = {item['slug']: item for item in json.loads(manifest.split('=', 1)[1].strip().removesuffix(';'))}
    unknown = set(args.slugs) - items.keys()
    if unknown:
        parser.error(f'Unknown transition: {", ".join(sorted(unknown))}')
    handler = functools.partial(QuietHandler, directory=SITE)
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path=os.environ.get('CHROMIUM_EXECUTABLE'),
                    args=['--enable-unsafe-swiftshader'],
                )
                page = browser.new_page(viewport={'width': WIDTH, 'height': HEIGHT})
                for slug in args.slugs or items:
                    encode(page, f'http://127.0.0.1:{server.server_port}', items[slug])
                browser.close()
        finally:
            server.shutdown()


if __name__ == '__main__':
    main()
