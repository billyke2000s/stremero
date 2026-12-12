"""Synthesise the original sound for every intro template (except Classic).

Run: python3 scripts/build-intro-sounds.py   (needs numpy, scipy and ffmpeg)
Writes site/_intros/sounds/<template>.mp3. Every sound is generated here from
oscillators and seeded noise, so nothing is sampled from anyone else's audio.
The timings match the template defaults in site/intro-renderer.js.
"""
import pathlib
import subprocess
import tempfile
import wave

import numpy as np
from scipy.signal import butter, sosfilt

RATE = 44100
OUT = pathlib.Path(__file__).resolve().parent.parent / 'site' / '_intros' / 'sounds'


def timeline(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def noise(n, seed):
    return np.random.default_rng(seed).uniform(-1, 1, n)


def lowpass(x, hz, order=2):
    return sosfilt(butter(order, hz, 'low', fs=RATE, output='sos'), x)


def highpass(x, hz, order=2):
    return sosfilt(butter(order, hz, 'high', fs=RATE, output='sos'), x)


def bandpass(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'band', fs=RATE, output='sos'), x)


def saw(freq, t):
    phase = np.cumsum(np.broadcast_to(freq, t.shape)) / RATE
    return 2 * (phase % 1) - 1


def square(freq, t, duty=.5):
    phase = np.cumsum(np.broadcast_to(freq, t.shape)) / RATE
    return np.where(phase % 1 < duty, 1.0, -1.0)


def sine(freq, t):
    return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(freq, t.shape)) / RATE)


def hit(t, at, decay, attack=.004):
    """An envelope starting at `at` seconds with exponential decay."""
    d = t - at
    return np.where(d < 0, 0, np.minimum(1, d / attack) * np.exp(-np.maximum(d, 0) / decay))


def place(track, sound, at):
    start = int(at * RATE)
    end = min(len(track), start + len(sound))
    if end > start:
        track[start:end] += sound[:end - start]


def note(name):
    names = {'C': -9, 'C#': -8, 'D': -7, 'D#': -6, 'E': -5, 'F': -4, 'F#': -3, 'G': -2, 'G#': -1, 'A': 0, 'A#': 1, 'B': 2}
    return 440 * 2 ** ((names[name[:-1]] + 12 * (int(name[-1]) - 4)) / 12)


def reverb(x, seconds=1.2, mix=.25, seed=1):
    ir_t = timeline(seconds)
    ir = noise(len(ir_t), seed) * np.exp(-ir_t / (seconds / 5))
    wet = np.convolve(x, ir)[:len(x)]
    wet /= max(1e-9, np.abs(wet).max())
    return x * (1 - mix) + wet * mix * np.abs(x).max()


def finish(x, total):
    x = x[:int(total * RATE)]
    x = np.pad(x, (0, max(0, int(total * RATE) - len(x))))
    fade = int(.3 * RATE)
    x[-fade:] *= np.linspace(1, 0, fade)
    x[:64] *= np.linspace(0, 1, 64)
    return x / max(1e-9, np.abs(x).max()) * .89


# Each function returns (samples, total seconds). Totals equal lead + reveal + hold.

def leader():
    total, t = 5.2, timeline(5.2)
    out = np.zeros_like(t)
    # Projector rattle: filtered noise clicks at 24 frames per second.
    clicks = np.zeros_like(t)
    for i, at in enumerate(np.arange(0, total, 1 / 24)):
        place(clicks, noise(int(.006 * RATE), 100 + i) * np.linspace(1, 0, int(.006 * RATE)), at)
    out += bandpass(clicks, 900, 5000) * .35 + lowpass(noise(len(t), 3), 400) * .05
    for at in (0, 1, 2):  # countdown beeps
        b = timeline(.12)
        place(out, sine(1000, b) * np.minimum(1, (.12 - b) * 60) * .45, at)
    chord = sum(sine(note(n), t) for n in ('C3', 'G3', 'E4', 'C5'))
    out += reverb(chord * hit(t, 3.0, 1.1, .03) * .35, 1.5, .35, 4)
    return out, total


def trailer():
    total, t = 4.6, timeline(4.6)
    def braam(at, base, length, seed):
        tt = timeline(length)
        tone = sum(saw(base * m * (1 + d), tt) for m, d in ((1, 0), (1, .006), (2, -.004), (1.5, .003)))
        env = np.minimum(1, tt / .05) * np.exp(-tt / (length * .45))
        tone = lowpass(tone, 300 + 1500 * np.exp(-tt[0] / 1)) * env
        sub = sine(base / 2, tt) * env
        out = np.zeros_like(t)
        place(out, tone * .5 + sub * .6, at)
        return out
    out = braam(0, 55, 1.6, 1) * .7 + braam(1.6, 49, 2.6, 2)
    boom = timeline(1.2)
    place(out, sine(70 * np.exp(-boom * 3) + 30, boom) * np.exp(-boom / .4) * .9, 1.6)
    place(out, lowpass(noise(len(boom), 7), 1500) * np.exp(-boom / .15) * .5, 1.6)
    shimmer = sum(sine(note(n), t) for n in ('A5', 'E6', 'A6')) * hit(t, 3.0, 1.0, .4) * .08
    return reverb(out + shimmer, 2.0, .3, 9), total


def orbital():
    total = 15
    t = timeline(total)
    lead = 5

    def smooth(start, end):
        p = np.clip((t - start) / (end - start), 0, 1)
        return p * p * (3 - 2 * p)

    rise = smooth(.5, lead) * (1 - smooth(lead, lead + .35))
    bed = smooth(0, 2.4)
    pad = sum(sine(note(n) * (1 + .002 * index), t) * level
              for index, (n, level) in enumerate([
                  ('D1', .11), ('A1', .07), ('D2', .05), ('A2', .02), ('F3', .016)
              ]))
    air = bandpass(noise(len(t), 71), 180, 3900)
    rumble = lowpass(noise(len(t), 72), 160)
    out = pad * bed * (.45 + rise) + air * (.035 * bed + .24 * rise) + rumble * .35 * rise
    out += sum(lowpass(saw(note(n), t), 900) for n in ('D2', 'A2', 'D3')) * hit(t, lead, 1.5, .04) * .17
    boom = timeline(1.7)
    place(out, sine(74 * np.exp(-boom * 7) + 36, boom) * np.exp(-boom / .39) * .65, lead)
    chime = timeline(.7)
    for at, key in ((10.2, 'D5'), (11.2, 'F5'), (12.2, 'A5')):
        f = note(key)
        pulse = sine(f, chime) + .23 * sine(f * 2.02, chime)
        place(out, pulse * hit(chime, 0, .12, .009) * .18, at)
    for key in ('D4', 'A4', 'D5', 'F5'):
        out += (sine(note(key), t) + .13 * sine(2 * note(key), t)) * hit(t, 13.2, .38, .025) * .10
    return out * (1 - smooth(14.2, 15)), total

def curtain():
    total, t = 4.4, timeline(4.4)
    out = np.zeros_like(t)
    rng = np.random.default_rng(5)
    hits = np.arange(0, 1.8, 1 / 28)
    for i, at in enumerate(hits):
        n = timeline(.05)
        level = .25 + .75 * (at / 1.8) ** 1.6
        place(out, bandpass(noise(len(n), 200 + i), 150, 4000) * np.exp(-n / .018) * level * rng.uniform(.8, 1), at)
    crash = timeline(2.6)
    place(out, highpass(noise(len(crash), 8), 3500) * np.exp(-crash / .7) * .6, 1.8)
    brass = np.zeros_like(t)
    for n in ('C3', 'G3', 'C4', 'E4', 'G4'):
        brass += lowpass(saw(note(n), t), 1800)
    out += brass * hit(t, 1.8, 1.4, .06) * .25
    return reverb(out, 1.6, .3, 6), total


def warp():
    total, t = 4.4, timeline(4.4)
    rise = np.clip(t / 1.8, 0, 1)
    whoosh = noise(len(t), 11)
    whoosh = bandpass(whoosh, 200, 6000) * (rise ** 2) * np.where(t < 1.8, 1, np.exp(-(t - 1.8) / .1))
    tone = sine(120 + 900 * rise ** 3, t) * rise ** 2 * (t < 1.8) * .3
    boom = timeline(1.6)
    impact = np.zeros_like(t)
    place(impact, sine(90 * np.exp(-boom * 4) + 28, boom) * np.exp(-boom / .5), 1.8)
    pad = sum(sine(note(n) * (1 + .002 * k), t) for k, n in enumerate(('D3', 'A3', 'D4', 'F#4', 'A4', 'E5')))
    pad *= np.clip((t - 1.8) / .3, 0, 1) * .1
    return reverb(whoosh * .6 + tone + impact + pad, 2.2, .35, 12), total


def noir():
    total, t = 4.6, timeline(4.6)
    rain = lowpass(highpass(noise(len(t), 21), 1200), 7000) * .18
    thunder = lowpass(noise(len(t), 22), 160) * hit(t, .45, .9, .2) * 1.4
    def piano(f, at, length=2.5):
        tt = timeline(length)
        s = sum(sine(f * k, tt) / k ** 1.5 for k in range(1, 6)) * np.exp(-tt / .9) * np.minimum(1, tt / .005)
        out = np.zeros_like(t)
        place(out, s, at)
        return out
    keys = piano(note('D2'), 0) + piano(note('A2'), 0) * .5 + piano(note('F3'), 1.4) * .4 + piano(note('C#4'), 1.4) * .3
    clicks = np.zeros_like(t)
    for i, at in enumerate(1.4 + np.arange(10) / 10 * 1.6 * .85):
        c = timeline(.03)
        place(clicks, bandpass(noise(len(c), 300 + i), 1500, 6000) * np.exp(-c / .006), at)
    bell = timeline(1.5)
    ding = np.zeros_like(t)
    place(ding, (sine(2093, bell) + .4 * sine(4186, bell)) * np.exp(-bell / .5) * .25, 1.4 + 1.6 * .9)
    return reverb(rain + thunder + keys * .5 + clicks * .6 + ding, 1.4, .25, 23), total


NEON_TITLE = [(0, .06), (.14, .2), (.32, .36), (.42, .7), (.78, 99)]
NEON_SUB = [(.6, .65), (.72, .75), (.9, 99)]


def neon():
    total, t = 4.0, timeline(4.0)
    lead, reveal = 1.0, 1.2
    gate = np.zeros_like(t)
    for a, b in NEON_TITLE + NEON_SUB:
        gate[(t >= lead + a) & (t < lead + min(b, 9))] = 1
    gate = lowpass(gate, 60, 1)
    hum = (saw(120, t) * .5 + sine(60, t)) * .5
    hum = lowpass(hum, 900) * gate * .5
    clicks = np.zeros_like(t)
    for i, (a, _) in enumerate(NEON_TITLE + NEON_SUB):
        c = timeline(.02)
        place(clicks, highpass(noise(len(c), 400 + i), 2000) * np.exp(-c / .004), lead + a)
    synth = sum(lowpass(saw(note(n), t), 1200) for n in ('E3', 'B3', 'G4')) * hit(t, lead + .78, 1.6, .2) * .12
    return hum + clicks * .7 + synth + lowpass(noise(len(t), 41), 200) * .03, total


def glitch():
    total, t = 3.6, timeline(3.6)
    out = np.zeros_like(t)
    rng = np.random.default_rng(31)
    for i in range(26):
        at = rng.uniform(0, 1.75) if i < 22 else [2.25, 2.3, 3.0, 3.03][i - 22]
        n = timeline(rng.uniform(.02, .09))
        burst = np.round(noise(len(n), 500 + i) * 4) / 4
        burst = np.repeat(burst[::rng.integers(4, 24)], 30)[:len(n)]
        place(out, burst * rng.uniform(.2, .5), at)
    for i, at in enumerate((0.1, .4, .62, .8)):
        b = timeline(.06)
        place(out, square(rng.uniform(600, 2400), b) * .15 * np.exp(-b / .02), at)
    bass = timeline(1.5)
    place(out, (sine(55, bass) + .3 * square(55, bass)) * np.exp(-bass / .45) * .8, .9)
    sub = timeline(.6)
    place(out, sine(220 * np.exp(-sub * 5) + 40, sub) * np.exp(-sub / .2) * .6, .9)
    return out, total


def synthwave():
    total, t = 4.4, timeline(4.4)
    out = np.zeros_like(t)
    step = .125
    arp = ['A3', 'C4', 'E4', 'A4', 'E4', 'C4', 'A3', 'C4', 'F3', 'A3', 'C4', 'F4']
    for i, at in enumerate(np.arange(0, 1.4, step)):
        n = timeline(step)
        f = note(arp[i % len(arp)])
        place(out, lowpass(saw(f, n) + saw(f * 1.005, n), 2500) * np.exp(-n / .08) * .25, at)
    snare = timeline(1.5)
    sn = bandpass(noise(len(snare), 51), 300, 7000) * np.exp(-snare / .25)
    place(out, reverb(sn, 1.2, .5, 52) * .7, 1.4)
    kick = timeline(.5)
    place(out, sine(120 * np.exp(-kick * 18) + 45, kick) * np.exp(-kick / .2), 1.4)
    pad = sum(lowpass(saw(note(n) * (1 + .003 * k), t), 1400) for k, n in enumerate(('A2', 'E3', 'A3', 'C4', 'E4')))
    out += pad * np.clip((t - 1.4) / .4, 0, 1) * .09
    lead_line = np.zeros_like(t)
    for at, n in ((2.0, 'E5'), (2.375, 'D5'), (2.75, 'C5'), (3.125, 'E5')):
        nn = timeline(.36)
        place(lead_line, square(note(n), nn, .3) * np.exp(-nn / .25) * .08, at)
    return reverb(out + lowpass(lead_line, 3000), 1.4, .25, 53), total


def arcade():
    total, t = 4.0, timeline(4.0)
    out = np.zeros_like(t)
    for i, at in enumerate(np.arange(10) * .12):
        b = timeline(.06)
        place(out, square(note('C5') * 2 ** (i / 12), b) * .18 * (b < .05), at)
    fanfare = [('C5', 0), ('E5', .1), ('G5', .2), ('C6', .3), ('G5', .45), ('C6', .55)]
    for n, at in fanfare:
        b = timeline(.14 if at < .55 else .5)
        place(out, square(note(n), b, .25) * .2 * np.exp(-b / (.08 if at < .55 else .3)), 1.2 + at)
        place(out, square(note(n) / 2, b, .5) * .1 * np.exp(-b / .1), 1.2 + at)
    coin = timeline(.4)
    coin_tone = np.where(coin < .07, square(note('B5'), coin), square(note('E6'), coin)) * np.exp(-coin / .15) * .2
    place(out, coin_tone, 2.3)
    for k in range(3):  # "press start" blips
        b = timeline(.05)
        place(out, square(note('A5'), b) * .08, 2.8 + k * .45)
    return out, total


def surge():
    total, t = 4.0, timeline(4.0)
    rise = np.clip(t / 1.3, 0, 1)
    riser = bandpass(noise(len(t), 61), 300, 8000) * rise ** 3 * (t < 1.3) * .6
    riser += sine(80 + 700 * rise ** 2, t) * rise ** 2 * (t < 1.3) * .25
    crackle = np.zeros_like(t)
    rng = np.random.default_rng(62)
    for i in range(40):
        at = rng.uniform(.4, 1.3)
        c = timeline(.015)
        place(crackle, highpass(noise(len(c), 600 + i), 3000) * np.exp(-c / .003) * rng.uniform(.2, .6), at)
    boom = timeline(2.4)
    impact = np.zeros_like(t)
    place(impact, sine(110 * np.exp(-boom * 5) + 30, boom) * np.exp(-boom / .7), 1.3)
    place(impact, lowpass(noise(len(boom), 63), 2500) * np.exp(-boom / .25) * .7, 1.3)
    return reverb(riser + crackle + impact, 2.0, .3, 64), total


def stage():
    total, t = 8, timeline(8)
    out = lowpass(noise(len(t), 81), 330) * .19 * np.minimum(t / 1.6, 1)
    for at, freq in ((.372, 83), (1.023, 92), (1.643, 108), (2.263, 123)):
        click = timeline(.16)
        sound = .32 * sine(freq * np.exp(-click * 10) + 31, click)
        sound += .18 * bandpass(noise(len(click), int(freq)), 950, 4100)
        place(out, sound * np.exp(-click / .028), at)
    chord = sum(lowpass(saw(note(n), t), 1500) + .4 * sine(note(n), t)
                for n in ('C3', 'G3', 'C4', 'E4', 'G4'))
    out += chord * hit(t, 3.1, 1.72, .078) * .13
    drum = timeline(1.4)
    boom = sine(83 * np.exp(-drum * 9) + 35, drum) * np.exp(-drum / .26)
    place(out, boom * .69 + highpass(noise(len(drum), 82), 1600) * np.exp(-drum / .26) * .15, 3.1)
    for i, n in enumerate(('C5', 'E5', 'G5')):
        out += sine(note(n), t) * hit(t, 3.3 + i * .16, 1.15, .025) * .10
    return out * (1 - np.clip((t - 6.5) / 1.5, 0, 1)), total


def cabinet():
    total, t = 6, timeline(6)

    def swell(start, end):
        p = np.clip((t - start) / (end - start), 0, 1)
        return p * p * (3 - 2 * p)

    # Relay contact and the spring vibrating behind it.
    out = np.zeros_like(t)
    click = timeline(.20)
    contact = bandpass(noise(len(click), 991), 560, 4150)
    spring = sine(310 * np.exp(-click * 24) + 94, click)
    place(out, contact * hit(click, 0, .014, .0015) * .54
          + spring * hit(click, 0, .061) * .35, .09)
    place(out, -contact * hit(click, 0, .009, .0012) * .16, .123)

    # A single sliding tone and switch-mode buzz build as the raster opens.
    scan = swell(.15, 1.95)
    carrier = 230 + 1580 * scan
    tube = sine(carrier, t) * (.62 + .38 * sine(45, t))
    tube += .12 * sine(carrier * 1.49, t)
    out += tube * swell(.16, .48) * (1 - swell(1.94, 2.24)) * .066
    out += bandpass(noise(len(t), 992), 340, 2840) * swell(.28, 1.44) * (1 - swell(2.01, 2.44)) * .19

    sweep = timeline(.24)
    for i, at in enumerate((.484, .671, .858, 1.045)):
        air = bandpass(noise(len(sweep), 993 + i), 680 + i * 240, 1600 + i * 340)
        place(out, air * hit(sweep, 0, .063, .018) * (.34 - i * .033), at)

    # The title catches on a short cabinet thump, then the electrical hum settles.
    weight = timeline(.74)
    thump = sine(35 + 57 * np.exp(-weight * 12), weight)
    knock = bandpass(noise(len(weight), 997), 145, 1120)
    place(out, thump * hit(weight, 0, .185, .013) * .79
          + knock * hit(weight, 0, .085, .006) * .29
          + sine(143, weight) * hit(weight, 0, .108, .014) * .15, 2.2)
    hum = .11 * sine(100, t) + .045 * sine(200, t) + .018 * sine(300, t)
    out += hum * swell(2.08, 2.46) * (1 - swell(3.12, 5.86))
    return out, total


def woofer():
    total, t = 6.4, timeline(6.4)
    drop = 2.2
    elapsed = np.maximum(t - drop, 0)

    def smooth(start, end):
        p = np.clip((t - start) / (end - start), 0, 1)
        return p * p * (3 - 2 * p)

    rise = smooth(.12, 1.94) * (1 - smooth(2.00, 2.16))
    riser_freq = 42 + 24 * rise
    out = (sine(riser_freq, t) + .36 * sine(riser_freq*2, t)) * rise * .22
    out += bandpass(noise(len(t), 802), 180, 1200) * rise * .37

    # Pull the pitch down on impact, then hold the bass under the title.
    pitch = 61 - 5 * smooth(3.03, 3.17) + 13 * np.exp(-elapsed*16)
    pitch += 3 * np.sin(2*np.pi*2.2*elapsed) * smooth(2.35, 2.7)
    phase = 2*np.pi*np.cumsum(pitch)/RATE
    pulse = .79 + .21 * (.5 + .5*np.cos(2*np.pi*elapsed/.42))
    sustain = smooth(drop, drop+.024) * (1 - smooth(5.64, 6.28)) * pulse
    # Upper harmonics keep the bass rhythm audible on speakers with little sub extension.
    sub = np.sin(phase) * .91
    growl = (.41*np.sin(2*phase-.15) + .32*np.sin(3*phase-.85)
             + .21*np.sin(4*phase-1.17) + .14*np.sin(5*phase-1.58)
             + .075*np.sin(6*phase-2.0))
    texture = .73 + .27 * (.5 + .5*np.sin(2*np.pi*2.38*elapsed))
    out += np.tanh(1.55*(sub + growl*texture)) * sustain * .92

    for index, (at, level) in enumerate(((drop, 1), (drop + .84, .75))):
        beat = timeline(.42)
        low = sine(54 + 84*np.exp(-beat*24), beat) * hit(beat, 0, .091, .006)
        snap = bandpass(noise(len(beat), 803 + index), 190, 3100) * hit(beat, 0, .047, .004)
        place(out, (low*.62 + snap*.36)*level, at)

    return np.tanh(1.04*out), total


SOUNDS = {'leader': leader, 'trailer': trailer, 'orbital': orbital, 'curtain': curtain, 'stage': stage, 'warp': warp, 'noir': noir,
          'neon': neon, 'glitch': glitch, 'synthwave': synthwave, 'arcade': arcade, 'cabinet': cabinet, 'woofer': woofer, 'surge': surge}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in SOUNDS.items():
        samples, total = make()
        pcm = (finish(np.asarray(samples, dtype=float), total) * 32767).astype('<i2')
        with tempfile.TemporaryDirectory() as tmp:
            wav = pathlib.Path(tmp) / 'sound.wav'
            with wave.open(str(wav), 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm.tobytes())
            target = OUT / f'{name}.mp3'
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav), '-codec:a', 'libmp3lame',
                            '-b:a', '128k', '-map_metadata', '-1', str(target)], check=True)
        print(f'{target.relative_to(OUT.parent.parent.parent)}: {total:.2f}s')


if __name__ == '__main__':
    main()
