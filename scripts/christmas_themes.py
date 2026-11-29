"""Original Christmas themes (the Christmas collection). Built alongside the game and Halloween themes by
scripts/build-game-overlays.py; no external artwork. Like the Halloween themes they start from the Tactical Ops layout
(webcam bottom-right, latest boxes along the top) and replace every part's decoration and CSS.
Rules from game_themes.py apply: plain CSS, ::before/::after only, no @media, keyframes prefixed with the theme id."""
import math, random
from copy import deepcopy
from game_themes_rich import TACTICAL

def _f(v): return ('%.1f' % v).rstrip('0').rstrip('.')

# ------------------------------------------------------------------ shared drawings (plain SVG, no ids, so they can repeat)
def wreath():
    """a pine wreath with berries and a red bow"""
    random.seed(12); leaves, berries = [], []
    for i in range(54):
        a = 2 * math.pi * i / 54; r = 62 + (i % 3 - 1) * 9
        x, y = 100 + math.cos(a) * r, 100 + math.sin(a) * r
        col = ('#24553a', '#2f6b47', '#1b4430')[i % 3]
        leaves.append(f'<ellipse cx="{_f(x)}" cy="{_f(y)}" rx="17" ry="6" fill="{col}" transform="rotate({_f(math.degrees(a) + 60 + random.randint(-25, 25))} {_f(x)} {_f(y)})"/>')
    for i in range(9):
        a = 2 * math.pi * i / 9 + .3; r = 60 + random.randint(-8, 8)
        berries.append(f'<circle cx="{_f(100 + math.cos(a) * r)}" cy="{_f(100 + math.sin(a) * r)}" r="5.5" fill="#c8302c" stroke="#7a1716" stroke-width="1.5"/>'
                       f'<circle cx="{_f(98.5 + math.cos(a) * r)}" cy="{_f(98 + math.sin(a) * r)}" r="1.6" fill="#ffd9c9"/>')
    bow = ('<g transform="translate(100 164)"><path d="M0 0C-24-22-52-14-46 6C-40 22-14 12 0 0Z" fill="#c8302c" stroke="#7a1716" stroke-width="2"/>'
           '<path d="M0 0C24-22 52-14 46 6C40 22 14 12 0 0Z" fill="#c8302c" stroke="#7a1716" stroke-width="2"/>'
           '<path d="M-4 4L-22 40L-10 36L-4 46L2 8ZM4 4L22 40L10 36L4 46L-2 8Z" fill="#a82522"/>'
           '<rect x="-8" y="-7" width="16" height="14" rx="4" fill="#e0453f" stroke="#7a1716" stroke-width="2"/></g>')
    return ('<svg viewBox="0 0 200 220" aria-hidden="true"><circle cx="100" cy="100" r="66" fill="none" stroke="#14301f" stroke-width="30"/>'
            + ''.join(leaves) + ''.join(berries) + bow + '</svg>')

HOLLY = ('<svg class="xm-holly" viewBox="0 0 110 74" aria-hidden="true">'
         '<path d="M55 40C44 30 36 33 28 24C26 31 19 31 15 27C15 33 9 36 3 35C9 41 8 47 3 50C12 50 15 55 15 60C20 55 27 57 30 61C33 52 45 48 55 40Z" fill="#2b6a43" stroke="#163a25" stroke-width="2"/>'
         '<path d="M55 40C66 30 74 33 82 24C84 31 91 31 95 27C95 33 101 36 107 35C101 41 102 47 107 50C98 50 95 55 95 60C90 55 83 57 80 61C77 52 65 48 55 40Z" fill="#24603b" stroke="#163a25" stroke-width="2"/>'
         '<path d="M55 40L12 44M55 40L98 44" stroke="#163a25" stroke-width="1.5" fill="none"/>'
         '<circle cx="48" cy="38" r="8" fill="#c8302c" stroke="#7a1716" stroke-width="1.5"/><circle cx="62" cy="38" r="8" fill="#d4372f" stroke="#7a1716" stroke-width="1.5"/>'
         '<circle cx="55" cy="27" r="8" fill="#b82a27" stroke="#7a1716" stroke-width="1.5"/>'
         '<circle cx="45.5" cy="35.5" r="2.2" fill="#ffd9c9"/><circle cx="59.5" cy="35.5" r="2.2" fill="#ffd9c9"/><circle cx="52.5" cy="24.5" r="2.2" fill="#ffd9c9"/></svg>')

def flake(cls='', stroke='#e8f4ff', width=3):
    arm = 'M50 50V8M50 22L40 12M50 22L60 12M50 34L42 27M50 34L58 27'
    arms = ''.join(f'<path d="{arm}" transform="rotate({a} 50 50)"/>' for a in range(0, 360, 60))
    body = arms + '<circle cx="50" cy="50" r="5"/>'
    return (f'<svg class="{cls}" viewBox="0 0 100 100" aria-hidden="true"><g fill="none" stroke-linecap="round">'
            f'<g stroke="#0d1a33" stroke-opacity=".75" stroke-width="{width + 3}">' + body + '</g>'
            f'<g stroke="{stroke}" stroke-width="{width}">' + body + '</g></g></svg>')

SNOWCAP = ('<svg class="ss-cap" viewBox="0 0 200 22" preserveAspectRatio="none" aria-hidden="true">'
           '<path d="M0 12C4 2 14 3 20 6C28 0 40 1 46 6C56 0 68 2 74 7C84 1 96 2 102 6C112 0 124 2 130 7C140 1 152 2 158 6C168 0 182 2 188 7C194 3 200 6 200 12'
           'L200 14L196 14L194 21L191 14L170 14L168 19L165 14L139 14L137 22L134 14L110 14L108 18L105 14L78 14L76 21L73 14L46 14L44 18L41 14L18 14L16 21L13 14L0 14Z" '
           'fill="#f4f9ff"/><path d="M0 13H200" stroke="#bcd6ee" stroke-width="1.5"/></svg>')

def ornaments():
    """three snowflakes hanging on threads, gently swaying"""
    out = []
    for i, (x, length, size, d) in enumerate([(30, 40, 78, 0), (118, 96, 60, .9), (192, 22, 50, 1.6)]):
        out.append(f'<div class="ss-orn" style="left:{x}px;--len:{length}px;--size:{size}px;animation-delay:-{d}s"><i></i>{flake("", "#e8f4ff", 4)}</div>')
    return ''.join(out)

PEPPERMINT = ('<svg class="cc-mint" viewBox="0 0 140 80" aria-hidden="true">'
              '<path d="M30 40L4 22L10 40L4 58Z" fill="#f4f1ec" stroke="#c9c2b8" stroke-width="2"/><path d="M110 40L136 22L130 40L136 58Z" fill="#f4f1ec" stroke="#c9c2b8" stroke-width="2"/>'
              '<circle cx="70" cy="40" r="36" fill="#fbfaf7" stroke="#d8d0c6" stroke-width="2"/>'
              + ''.join(f'<path d="M70 40L70 6A34 34 0 0 1 92 14Z" fill="#e2333f" transform="rotate({a} 70 40)"/>' for a in range(0, 360, 60)) +
              '<circle cx="70" cy="40" r="7" fill="#fbfaf7"/><ellipse cx="56" cy="24" rx="10" ry="5" fill="#fff" opacity=".7" transform="rotate(-30 56 24)"/></svg>')

GINGER = ('<svg class="cc-ginger" viewBox="0 0 120 74" aria-hidden="true">'
          '<path d="M60 4C47 4 40 14 40 25C40 33 44 39 50 42L22 44C13 45 12 58 22 58L98 58C108 58 107 45 98 44L70 42C76 39 80 33 80 25C80 14 73 4 60 4Z" fill="#b8733a" stroke="#7d4a22" stroke-width="2.5"/>'
          '<circle cx="53" cy="23" r="3.4" fill="#2b170c"/><circle cx="67" cy="23" r="3.4" fill="#2b170c"/>'
          '<path d="M52 31Q60 37 68 31" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round"/>'
          '<path d="M24 48Q27 52 24 55M33 47Q36 51 33 56M96 48Q93 52 96 55M87 47Q84 51 87 56" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/>'
          '<circle cx="47" cy="29" r="3" fill="#e88a8a" opacity=".7"/><circle cx="73" cy="29" r="3" fill="#e88a8a" opacity=".7"/>'
          '<rect x="0" y="58" width="120" height="16" fill="none"/></svg>')

PRESENTS = ('<svg viewBox="0 0 220 200" aria-hidden="true">'
            # big box
            '<rect x="20" y="90" width="120" height="100" rx="4" fill="#e2333f" stroke="#8d1520" stroke-width="3"/>'
            '<rect x="20" y="90" width="120" height="100" rx="4" fill="none" stroke="#ffffff22" stroke-width="10" stroke-dasharray="6 14"/>'
            '<rect x="12" y="74" width="136" height="24" rx="4" fill="#f04a55" stroke="#8d1520" stroke-width="3"/>'
            '<rect x="70" y="74" width="20" height="116" fill="#f7f3ea" stroke="#c9c2b8" stroke-width="2"/>'
            '<path d="M80 74C60 40 30 52 44 68C52 77 70 76 80 74ZM80 74C100 40 130 52 116 68C108 77 90 76 80 74Z" fill="#f7f3ea" stroke="#c9c2b8" stroke-width="2.5"/>'
            # small box
            '<rect x="132" y="128" width="72" height="62" rx="4" fill="#2f9e76" stroke="#17573f" stroke-width="3"/>'
            '<rect x="127" y="118" width="82" height="16" rx="3" fill="#3cb489" stroke="#17573f" stroke-width="3"/>'
            '<rect x="161" y="118" width="14" height="72" fill="#ffd36b" stroke="#b58a26" stroke-width="2"/>'
            '<path d="M168 118C156 96 138 104 146 114C151 120 162 120 168 118ZM168 118C180 96 198 104 190 114C185 120 174 120 168 118Z" fill="#ffd36b" stroke="#b58a26" stroke-width="2"/>'
            '</svg>')

def lights():
    """fairy lights hanging along the top edge of the webcam: a scalloped wire plus twinkling bulbs"""
    wire = '<svg class="fc-wire" viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true"><path d="M0 2' + ''.join(
        f'Q{_f(6.25 + 12.5 * k)} 18 {_f(12.5 * (k + 1))} 2' for k in range(8)) + '" fill="none" stroke="#2a2a22" stroke-width="1.6" vector-effect="non-scaling-stroke"/></svg>'
    cols = ['#ffcf5a', '#e2453c', '#5fc27a', '#5aa9ff']
    bulbs = ''.join(f'<i class="fc-bulb" style="left:{_f(6.25 + 12.5 * k)}%;--c:{cols[k % 4]};animation-delay:-{_f(k * .37 % 1.9)}s"></i>' for k in range(8))
    return '<div class="fc-lights" aria-hidden="true">' + wire + bulbs + '</div>'

SPARKS = ''.join(f'<i class="ss-f" style="left:{x}%;--s:{s}px;animation-delay:-{d}s;animation-duration:{t}s"></i>'
                 for x, s, d, t in [(8, 4, 0, 5.2), (22, 3, 2.1, 4.4), (37, 5, 1.2, 6.1), (51, 3, 3.4, 4.8), (66, 4, .6, 5.6), (79, 3, 2.7, 4.2), (92, 5, 1.8, 6.4)])

# ------------------------------------------------------------------ the three themes
GF = 'https://fonts.googleapis.com/css2?family='
SPEC = [
dict(id='firesidecabin', name='Fireside Cabin', style='cabin', tags='christmas xmas festive holiday december winter seasonal cosy cozy cabin fireplace tartan plaid fairy lights holly wreath red green gold',
     font=GF + 'Fraunces:wght@600;700&family=Nunito:wght@400;600;700;800&display=swap',
     fontBody="'Nunito',Arial,sans-serif", fontDisplay="'Fraunces',Georgia,serif",
     colours={'--accent': ('Fairy-light gold', '#e8b552'), '--text': ('Text', '#f7eedd'), '--cam-border': ('Webcam border', '#a8322c'),
              '--nameplate-bg': ('Name plate', '#8e2623'), '--alert-bg': ('Alert box', '#18261ced'), '--chat-bg': ('Chat messages', '#18261ce0'),
              '--chat-name': ('Chat names', '#f0b36a'), '--stat-bg': ('Latest boxes', '#18261ce8'), '--goal-fill': ('Goal bar', '#d0443a'),
              '--team': ('Holly green', '#5f9a62'), '--game-frame': ('Game frame', '#e8b552')},
     labels={'follower': 'PULLED UP A CHAIR', 'subscriber': 'ON THE NICE LIST', 'gift': 'PRESENTS UNDER THE TREE', 'cheer': 'CHRISTMAS CHEER',
             'tip': 'STOCKING STUFFER', 'raid': 'CAROLLERS AT THE DOOR'},
     chatTitle='FIRESIDE CHAT', transition='curtain'),
dict(id='silentsnow', name='Silent Snow', style='snow', tags='christmas xmas festive holiday december winter seasonal snow snowflake frost ice icy blue silver navy calm elegant',
     font=GF + 'Marcellus&family=Mulish:wght@400;600;700;800&display=swap',
     fontBody="'Mulish',Arial,sans-serif", fontDisplay="'Marcellus',Georgia,serif",
     colours={'--accent': ('Frost glow', '#a9dcff'), '--text': ('Text', '#eef6ff'), '--cam-border': ('Webcam border', '#d6ebff'),
              '--nameplate-bg': ('Name plate', '#0d1a33f0'), '--alert-bg': ('Alert box', '#0d1a33eb'), '--chat-bg': ('Chat messages', '#0d1a33db'),
              '--chat-name': ('Chat names', '#9fd3ff'), '--stat-bg': ('Latest boxes', '#0d1a33e3'), '--goal-fill': ('Goal bar', '#8fd0ff'),
              '--team': ('Silver', '#c4d3e6'), '--game-frame': ('Game frame', '#d6ebff')},
     labels={'follower': 'FIRST SNOWFALL', 'subscriber': 'WRAPPED UP WARM', 'gift': 'GIFTS IN THE SNOW', 'cheer': 'SPARKLING CHEER',
             'tip': 'WINTER WISHES', 'raid': 'A FLURRY ARRIVES'},
     chatTitle='SNOWED IN', transition='iris'),
dict(id='candycanelane', name='Candy Cane Lane', style='candy', tags='christmas xmas festive holiday december winter seasonal candy cane peppermint gingerbread presents sweet fun playful red white mint',
     font=GF + 'Lilita+One&family=Nunito:wght@400;600;700;800&display=swap',
     fontBody="'Nunito',Arial,sans-serif", fontDisplay="'Lilita One',Impact,sans-serif",
     colours={'--accent': ('Peppermint red', '#e8333f'), '--text': ('Text', '#fff8f3'), '--cam-border': ('Candy stripe', '#ffffff'),
              '--nameplate-bg': ('Name plate', '#3cb489'), '--alert-bg': ('Alert box', '#4a0f1ced'), '--chat-bg': ('Chat messages', '#4a0f1ce0'),
              '--chat-name': ('Chat names', '#7fe3bd'), '--stat-bg': ('Latest boxes', '#4a0f1ce8'), '--goal-fill': ('Goal bar', '#3cb489'),
              '--team': ('Mint', '#3cb489'), '--game-frame': ('Game frame', '#e8333f')},
     labels={'follower': 'SWEET NEW FOLLOW', 'subscriber': 'SUGAR RUSH SUB', 'gift': 'GIFTS UNWRAPPED', 'cheer': 'HOLIDAY CHEER',
             'tip': 'TREAT IN THE JAR', 'raid': 'PARADE INCOMING'},
     chatTitle='CANDY CANE LANE', transition='bands'),
]

CSS = {
'cabin': dict(
screen='.xm-scene-mark{position:absolute;left:30px;top:134px;width:190px;height:209px;filter:drop-shadow(0 10px 16px #0009)}.xm-scene-mark svg{width:100%;height:100%}',
cam="""
.cam{--ring:3px;border:3px solid var(--cam-border);border-radius:6px;box-shadow:0 0 0 5px #18261c,0 0 0 7px #e8b55255,0 10px 30px #000b}
.fc-lights{position:absolute;left:-6px;right:-6px;top:-34px;height:26px;z-index:3;pointer-events:none}
.fc-wire{position:absolute;left:0;top:0;width:100%;height:100%}
.fc-bulb{position:absolute;top:12px;width:13px;height:18px;margin-left:-6.5px;border-radius:50% 50% 50% 50%/60% 60% 40% 40%;background:var(--c);box-shadow:0 0 10px 2px var(--c);animation:firesidecabin-twinkle 1.9s ease-in-out infinite}
.fc-bulb::before{content:"";position:absolute;left:3px;top:-5px;width:7px;height:6px;border-radius:1px;background:#3b3a30}
.xm-holly{position:absolute;left:-34px;top:-40px;width:104px;height:70px;z-index:4;transform:rotate(-14deg);filter:drop-shadow(0 4px 6px #000a)}
.nameplate{left:-3px;right:-3px;top:auto;bottom:-44px;transform:none;padding:9px 18px;text-align:center;border-radius:0 0 8px 8px;font:700 18px var(--font-display);letter-spacing:.06em;color:#fff6e6;text-shadow:0 1px 2px #0008;
  background:repeating-linear-gradient(90deg,#00000038 0 6px,transparent 6px 18px,#ffffff14 18px 20px,transparent 20px 30px),repeating-linear-gradient(0deg,#00000038 0 6px,transparent 6px 18px,#ffffff14 18px 20px,transparent 20px 30px),var(--nameplate-bg);
  border:1px solid #5a1513;border-top:3px solid var(--accent);box-shadow:0 8px 20px #0008}
""",
alert="""
.alert{padding:18px 26px 18px 30px;border:1px solid #e8b55266;border-radius:10px;box-shadow:inset 0 0 0 4px #18261c,inset 0 0 0 5px #e8b55233,0 10px 28px #000a;background-image:radial-gradient(ellipse at 0 100%,#e8823a2e,transparent 65%)}
.alert::before{content:"";position:absolute;left:0;top:14px;bottom:14px;width:6px;border-radius:0 4px 4px 0;background:repeating-linear-gradient(180deg,var(--cam-border) 0 8px,var(--team) 8px 16px)}
.alert .xm-holly{left:auto;right:-26px;top:-30px;width:86px;height:58px;transform:rotate(12deg)}
.alert-icon{display:none}.alert-kind{font:800 13px var(--font-body);letter-spacing:.18em;color:var(--accent)}
.alert-name{font:700 32px var(--font-display);color:var(--text)}.alert-detail{font:600 17px var(--font-body);color:#c9d8bf}
""",
chat="""
.chat-title{padding:8px 14px;border-radius:8px 8px 0 0;font:700 15px var(--font-display);letter-spacing:.12em;color:#fff6e6;
  background:repeating-linear-gradient(90deg,#00000038 0 6px,transparent 6px 18px),repeating-linear-gradient(0deg,#00000038 0 6px,transparent 6px 18px),var(--nameplate-bg);border-bottom:2px solid var(--accent)}
.msg{padding:8px 14px;border-left:3px solid var(--team);border-radius:0 8px 8px 0;font:600 19px var(--font-body);box-shadow:0 3px 10px #0006}
.msg-user::before{content:""}.msg-head{font:800 16px var(--font-body)}.msg-role{border-radius:4px;background:var(--accent);color:#2a1b08}
""",
latest="""
.stat{padding:11px 14px 10px;border-radius:8px;border:1px solid #e8b55233;border-top:3px solid var(--cam-border);box-shadow:0 4px 14px #0008}
.stat::after{content:"";position:absolute;right:12px;top:-8px;width:9px;height:13px;border-radius:50% 50% 50% 50%/60% 60% 40% 40%;background:var(--accent);box-shadow:0 0 9px 2px var(--accent)}
.stat label{font:800 11px var(--font-body);letter-spacing:.14em;text-transform:uppercase;color:var(--accent)}
.stat strong{font:700 20px var(--font-body);color:var(--text)}.goal-track{height:6px;border-radius:6px;background:#ffffff1c}#goal-fill{border-radius:6px;background:repeating-linear-gradient(-45deg,var(--goal-fill) 0 8px,#f2ece0 8px 12px)}
"""),
'snow': dict(
screen='.xm-scene-mark{position:absolute;left:24px;top:116px;width:250px;height:230px}.ss-orn{position:absolute;top:0;width:var(--size);transform-origin:50% 0;animation:silentsnow-sway 5s ease-in-out infinite;filter:drop-shadow(0 0 5px #a9dcff88)}'
       '.ss-orn i{display:block;width:2px;box-shadow:0 0 0 1px #0d1a3366;height:var(--len);margin:0 auto;background:linear-gradient(#c4d3e600,#c4d3e6)}.ss-orn svg{display:block;width:var(--size);height:var(--size)}',
cam="""
.cam{--ring:2px;border:2px solid var(--cam-border);border-radius:4px;box-shadow:0 0 0 6px #0d1a33cc,0 0 0 7px #a9dcff55,0 0 30px #a9dcff33,0 10px 30px #000a}
.ss-cap{position:absolute;left:-11px;top:-15px;width:calc(100% + 22px);height:28px;z-index:3;filter:drop-shadow(0 3px 4px #0006)}
.ss-corner{position:absolute;width:58px;height:58px;z-index:4;filter:drop-shadow(0 0 6px #a9dcffaa);animation:silentsnow-spin 24s linear infinite}
.ss-corner.l{left:-30px;bottom:-30px}.ss-corner.r{right:-26px;top:-34px;width:46px;height:46px;animation-direction:reverse}
.nameplate{left:50%;right:auto;top:auto;bottom:-22px;transform:translateX(-50%);padding:8px 30px;border:1px solid #a9dcff88;border-radius:30px;text-align:center;
  font:400 19px var(--font-display);letter-spacing:.14em;text-transform:uppercase;color:var(--text);background:var(--nameplate-bg);box-shadow:0 0 18px #a9dcff33,0 6px 18px #0009}
""",
alert="""
.alert{padding:18px 28px;overflow:hidden;border:1px solid #a9dcff66;border-radius:14px;background-image:linear-gradient(160deg,#ffffff1a,transparent 45%),radial-gradient(ellipse at 100% 0,#a9dcff26,transparent 60%);box-shadow:inset 0 1px 0 #ffffff33,0 0 26px #a9dcff26,0 10px 28px #000a}
.ss-f{position:absolute;top:-8px;width:var(--s);height:var(--s);border-radius:50%;background:#fff;opacity:.85;animation:silentsnow-fall 5s linear infinite}
.alert .ss-flake{position:absolute;right:16px;top:50%;width:64px;height:64px;margin-top:-32px;opacity:.25;animation:silentsnow-spin 30s linear infinite}
.alert-icon{display:none}.alert-kind{font:800 13px var(--font-body);letter-spacing:.24em;color:var(--accent)}
.alert-name{font:400 34px var(--font-display);letter-spacing:.03em;color:var(--text);text-shadow:0 0 14px #a9dcff66}.alert-detail{font:600 17px var(--font-body);color:var(--team)}
""",
chat="""
.chat-title{padding:8px 14px;border-radius:12px 12px 0 0;font:400 16px var(--font-display);letter-spacing:.2em;color:var(--text);background:var(--nameplate-bg);border-bottom:1px solid #a9dcff77;box-shadow:inset 0 -10px 16px -12px #a9dcff55}
.msg{padding:8px 14px;border-left:2px solid var(--accent);border-radius:0 12px 12px 0;font:400 19px var(--font-body);background-image:linear-gradient(90deg,#a9dcff14,transparent 60%)}
.msg-user::before{content:"\\2744  ";color:var(--accent);font-size:13px}.msg-head{font:800 16px var(--font-body)}.msg-role{border-radius:10px;background:var(--team);color:#0d1a33}
""",
latest="""
.stat{padding:11px 15px;border-radius:12px;border:1px solid #a9dcff44;background-image:linear-gradient(160deg,#ffffff14,transparent 50%);box-shadow:inset 0 1px 0 #ffffff26,0 6px 16px #0008}
.stat::after{content:"";position:absolute;left:14px;right:14px;top:-1px;height:1px;background:linear-gradient(90deg,transparent,#ffffffcc,transparent)}
.stat label{font:800 11px var(--font-body);letter-spacing:.18em;text-transform:uppercase;color:var(--accent)}
.stat strong{font:700 20px var(--font-body);color:var(--text)}.goal-track{height:6px;border-radius:6px;background:#ffffff1f}#goal-fill{border-radius:6px;background:linear-gradient(90deg,#c4d3e6,var(--goal-fill));box-shadow:0 0 10px var(--goal-fill)}
"""),
'candy': dict(
screen='.xm-scene-mark{position:absolute;left:26px;top:150px;width:200px;height:182px;filter:drop-shadow(0 10px 14px #0009)}.xm-scene-mark svg{width:100%;height:100%}',
cam="""
.cam{--ring:12px;border:12px solid var(--accent);border-image:repeating-linear-gradient(-45deg,var(--cam-border) 0 14px,var(--accent) 14px 28px) 12;box-shadow:0 10px 30px #000a}
.cc-deco{position:absolute;inset:-12px;pointer-events:none;z-index:3}
.cc-deco .cc-ginger{position:absolute;left:42px;top:-56px;width:104px;height:64px;filter:drop-shadow(0 3px 4px #0008);animation:candycanelane-peek 4s ease-in-out infinite}
.cc-deco .cc-mint{position:absolute;right:-46px;top:-40px;width:126px;height:72px;transform:rotate(18deg);filter:drop-shadow(0 4px 6px #000a)}
.nameplate{left:50%;right:auto;top:auto;bottom:-30px;transform:translateX(-50%) rotate(-1.5deg);padding:8px 28px;border:3px solid #fff8f3;border-radius:30px;text-align:center;
  font:400 22px var(--font-display);letter-spacing:.04em;color:#fff;text-shadow:0 2px 0 #17573f;background:var(--nameplate-bg);box-shadow:0 5px 0 #17573f,0 10px 20px #0009}
""",
alert="""
.alert{padding:22px 28px 18px;overflow:hidden;border:3px solid #fff8f3;border-radius:18px;box-shadow:0 6px 0 #2b0710,0 12px 28px #000a}
.alert::before{content:"";position:absolute;left:0;right:0;top:0;height:9px;background:repeating-linear-gradient(-45deg,#fff8f3 0 10px,var(--accent) 10px 20px)}
.alert .cc-mint{position:absolute;right:-18px;bottom:-20px;width:110px;height:64px;transform:rotate(-16deg);opacity:.95}
.alert-icon{display:none}.alert-kind{font:800 14px var(--font-body);letter-spacing:.14em;color:var(--chat-name)}
.alert-name{font:400 38px var(--font-display);letter-spacing:.02em;color:var(--text);text-shadow:0 3px 0 #2b0710}.alert-detail{font:700 17px var(--font-body);color:#ffd5d8}
""",
chat="""
.chat-title{padding:7px 16px;border-radius:14px 14px 0 0;font:400 19px var(--font-display);letter-spacing:.05em;color:#fff;text-shadow:0 2px 0 #8d1520;
  background:repeating-linear-gradient(-45deg,#ffffff26 0 12px,transparent 12px 24px),var(--accent)}
.msg{padding:8px 14px;border-radius:12px;border:2px solid #ffffff22;font:600 19px var(--font-body);box-shadow:0 3px 0 #2b071099}
.msg-user::before{content:""}.msg-head{font:800 16px var(--font-body)}.msg-role{border-radius:8px;background:var(--team);color:#0f2e22}
""",
latest="""
.stat{padding:10px 14px 14px;border-radius:12px;border:2px solid #fff8f344;box-shadow:0 4px 0 #2b0710aa,0 8px 16px #0007;overflow:hidden}
.stat::after{content:"";position:absolute;left:0;right:0;bottom:0;height:6px;background:repeating-linear-gradient(-45deg,#fff8f3 0 8px,var(--accent) 8px 16px)}
.stat label{font:800 11px var(--font-body);letter-spacing:.12em;text-transform:uppercase;color:var(--chat-name)}
.stat strong{font:400 21px var(--font-display);letter-spacing:.02em;color:var(--text)}.goal-track{height:8px;border-radius:8px;background:#ffffff26;margin-top:5px}#goal-fill{border-radius:8px;background:repeating-linear-gradient(-45deg,var(--goal-fill) 0 8px,#a6f0d2 8px 14px)}
"""),
}

KEYFRAMES = {
'cabin': '@keyframes firesidecabin-twinkle{0%,100%{opacity:1;filter:brightness(1.1)}50%{opacity:.8;filter:brightness(.8)}}',
'snow': '@keyframes silentsnow-sway{0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg)}}'
        '@keyframes silentsnow-spin{to{transform:rotate(360deg)}}'
        '@keyframes silentsnow-fall{0%{transform:translate(0,0);opacity:0}10%{opacity:.85}100%{transform:translate(14px,140px);opacity:0}}',
'candy': '@keyframes candycanelane-peek{0%,70%,100%{transform:translateY(0) rotate(0)}78%{transform:translateY(-6px) rotate(-4deg)}86%{transform:translateY(-6px) rotate(4deg)}}',
}

DECOR = {
'cabin': dict(screen='<div class="xm-scene-mark">' + wreath() + '</div>', cam=lights() + HOLLY, alert=HOLLY),
'snow': dict(screen='<div class="xm-scene-mark">' + ornaments() + '</div>', cam=SNOWCAP + flake('ss-corner l') + flake('ss-corner r'), alert=SPARKS + flake('ss-flake')),
'candy': dict(screen='<div class="xm-scene-mark">' + PRESENTS + '</div>', cam='<div class="cc-deco">' + GINGER + PEPPERMINT + '</div>', alert=PEPPERMINT),
}

THEMES = []
for spec in SPEC:
    t = deepcopy(TACTICAL); st = spec['style']
    t.update(id=spec['id'], name=spec['name'], category='Christmas', forGame='an original Christmas theme', original=True, tags=spec['tags'],
             font=spec['font'], fontBody=spec['fontBody'], fontDisplay=spec['fontDisplay'], chatTitle=spec['chatTitle'], labels=dict(spec['labels']))
    t['vars'] = [[k, spec['colours'][k][0], spec['colours'][k][1]] for k, _, _ in TACTICAL['vars']]
    d = DECOR[st]
    t['screen'] = d['screen']
    t['decor'] = {'cam': d['cam'], 'alert': d['alert'], 'chat': '', 'stat': ''}
    t['css'] = dict(CSS[st])
    t['keyframes'] = KEYFRAMES[st]
    t['transition'] = spec['transition']
    t['hideScreenIn'] = ['chatting']          # the corner decoration would sit inside the big Just Chatting webcam
    THEMES.append(t)
