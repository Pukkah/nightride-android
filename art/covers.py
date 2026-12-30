#!/usr/bin/env python3
"""Draws the station covers and exports them into the app.

    python3 art/covers.py     (needs Google Chrome and Pillow)

Each cover is a lit scene above a horizon (sky glow, neon beams, emblem, silhouettes) that is
mirrored into a wet floor below it.
"""
import math, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "app/src/main/res/drawable-nodpi"
SIZE = 1024
H = 384  # horizon
INK = "#07040f"

polar = lambda r, deg, x=256, y=200: (x + r*math.cos(math.radians(deg)), y + r*math.sin(math.radians(deg)))
path = lambda pts, close=True: "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + ("Z" if close else "")
circle = lambda x, y, r: f"M{x-r},{y}a{r},{r} 0 1,0 {2*r},0a{r},{r} 0 1,0 {-2*r},0Z"
tri = lambda r, y=214: path([polar(r, a, 256, y) for a in (-90, 30, 150)])
down = lambda r, y=176: path([polar(r, a, 256, y) for a in (90, 210, 330)])


def beam(d, color, w=5, fill="none", halo=1.0, core=.9):
    """Neon tube: wide halo, tight halo, saturated tube, hot core."""
    a = f'd="{d}" stroke-linejoin="round" stroke-linecap="round"'
    return (f'<path {a} fill="none" stroke="{color}" stroke-width="{w*3.4}" opacity="{.6*halo}" filter="url(#b16)"/>'
            f'<path {a} fill="{fill}" stroke="{color}" stroke-width="{w*1.7}" opacity=".9" filter="url(#b4)"/>'
            f'<path {a} fill="none" stroke="{color}" stroke-width="{w}"/>'
            f'<path {a} fill="none" stroke="#fff" stroke-width="{w*.34}" opacity="{core}"/>')


def glow(x, y, rx, ry, color, o=1.0):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{color}" opacity="{o}" filter="url(#b40)"/>'


def ridge(seed, base, height, color, rim, dip=0.0, step=34, rim_o=.55):
    """Jagged mountain silhouette, lower in the middle by `dip`, with a rim light."""
    r, pts, x = random.Random(seed), [], -20
    while x < 540:
        k = 1 - dip * math.exp(-((x-256)/120)**2)
        pts.append((x, base - height * k * (.35 + .65*r.random()) if len(pts) % 2 else base - height * k * .28*r.random()))
        x += step * (.6 + .8*r.random())
    d = path([(-20, H+2)] + pts + [(540, H+2)])
    return f'<path d="{d}" fill="{color}"/><path d="{path(pts, False)}" fill="none" stroke="{rim}" stroke-width="1.6" opacity="{rim_o}"/>'


def palm(x, h, lean, rim, seed=0):
    r, y = random.Random(seed), H + 2
    tx, ty = x + lean*h*.16, y - h
    s = f'<path d="M{x-h*.022},{y}Q{x+lean*h*.02},{y-h*.55} {tx-h*.008},{ty}L{tx+h*.012},{ty}Q{x+lean*h*.05+h*.03},{y-h*.55} {x+h*.03},{y}Z" fill="{INK}"/>'
    for i in range(11):
        a = math.radians(-200 + i*22 + r.uniform(-6, 6))
        L = h * r.uniform(.30, .40)
        ex, ey = tx + math.cos(a)*L, ty + math.sin(a)*L*.62 + L*.34
        cx, cy = tx + math.cos(a)*L*.55, ty + math.sin(a)*L*.85 - L*.10
        s += f'<path d="M{tx:.1f},{ty:.1f}Q{cx:.1f},{cy-L*.09:.1f} {ex:.1f},{ey:.1f}Q{cx:.1f},{cy+L*.16:.1f} {tx:.1f},{ty:.1f}Z" fill="{INK}"/>'
        s += f'<path d="M{tx:.1f},{ty:.1f}Q{cx:.1f},{cy-L*.09:.1f} {ex:.1f},{ey:.1f}" fill="none" stroke="{rim}" stroke-width="1" opacity=".45"/>'
    return s


def dead_tree(x, h, seed, flip=1):
    r, out = random.Random(seed), []
    def branch(x, y, a, length, w):
        ex, ey = x + math.cos(a)*length, y - math.sin(a)*length
        mx, my = (x+ex)/2 + r.uniform(-.12, .12)*length, (y+ey)/2
        out.append(f'<path d="M{x:.1f},{y:.1f}Q{mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}" stroke="{INK}" stroke-width="{w:.1f}" fill="none" stroke-linecap="round"/>')
        if w > 1.1:
            for da in (r.uniform(.25, .55), -r.uniform(.3, .65)):
                branch(ex, ey, a + da, length * r.uniform(.62, .8), w * .62)
    branch(x, H+4, math.pi/2 + flip*.08, h*.34, h*.05)
    return "".join(out)


def skyline(seed, windows, rim, chimneys=False, low=30, high=120):
    r, s, x = random.Random(seed), "", -8
    while x < 520:
        w = r.randint(20, 42)
        k = 1 - .72*math.exp(-((x+w/2-256)/105)**2)
        h = r.uniform(low, high) * k + 8
        s += f'<rect x="{x}" y="{H-h:.0f}" width="{w}" height="{h+2:.0f}" fill="{INK}"/><path d="M{x},{H-h:.0f}h{w}" stroke="{rim}" stroke-width="1.5" opacity=".7"/>'
        if chimneys and r.random() < .55 and h > 34:
            s += f'<path d="M{x+6},{H-h:.0f}l2,-46h8l2,46Z" fill="{INK}"/>' + glow(x+12, H-h-52, 5, 5, windows, .9) + f'<circle cx="{x+12}" cy="{H-h-49:.0f}" r="1.8" fill="#fff"/>'
        for wy in range(int(H-h)+8, H-6, 9):
            for wx in range(x+5, x+w-5, 8):
                if r.random() < .3: s += f'<rect x="{wx}" y="{wy}" width="3" height="4" fill="{windows}" opacity="{r.uniform(.4, 1):.2f}"/>'
        x += w + r.randint(0, 4)
    return s


def scene(world, hot, mid, side, line, seed=1, floor=None, cy=215):
    """hot/mid/side: sky light from the centre outwards. line: floor seams."""
    r = random.Random(seed)
    stars = "".join(f'<circle cx="{r.random()*512:.0f}" cy="{r.random()*250:.0f}" r="{.5+r.random()*1.1:.1f}" fill="#fff" opacity="{.25+r.random()*.6:.2f}"/>' for _ in range(60))
    sky = (f'<rect width="512" height="{H}" fill="#090416"/>' + glow(20, 330, 130, 120, side, .75) + glow(492, 330, 130, 120, side, .75)
           + glow(256, cy+20, 200, 190, mid, .85) + glow(256, cy+40, 118, 118, hot, .95) + glow(256, H-6, 230, 26, mid, .9) + stars)
    if floor is None:
        seams = "".join(f"M{256+s*30},{H}L{256+s*(170+i*170)},512" for i in range(3) for s in (-1-i*.9, 1+i*.9))
        seams += "".join(f"M0,{H+128*(i/5)**1.9:.1f}H512" for i in range(1, 5))
        shards = ""
        for _ in range(26):
            t = r.random(); y = H + 10 + t*112; x = r.random()*512; w = 5 + t*20
            shards += f'<path d="M{x:.0f},{y:.0f}l{w*.4:.1f},{-w*.16:.1f}l{w*.6:.1f},{w*.1:.1f}l{-w*.3:.1f},{w*.14:.1f}Z" fill="{INK}" stroke="{line}" stroke-width=".9" stroke-opacity=".75"/>'
        floor = (f'<rect y="{H}" width="512" height="{512-H}" fill="#080410"/><g clip-path="url(#below)"><g mask="url(#fall)"><use href="#world" transform="translate(0,{2*H}) scale(1,-1)" filter="url(#wet)"/></g></g>'
                 f'<path d="{seams}" stroke="{line}" stroke-width="4" opacity=".35" fill="none" filter="url(#b4)"/><path d="{seams}" stroke="{line}" stroke-width="1.3" opacity=".8" fill="none"/>{shards}')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="{SIZE}" height="{SIZE}"><defs>
{"".join(f'<filter id="b{n}" filterUnits="userSpaceOnUse" x="-200" y="-200" width="912" height="912"><feGaussianBlur stdDeviation="{n}"/></filter>' for n in (4, 16, 40))}
<filter id="wet" filterUnits="userSpaceOnUse" x="-50" y="-50" width="612" height="612"><feGaussianBlur stdDeviation="1.1 3.2"/></filter>
<clipPath id="below"><rect y="{H}" width="512" height="{512-H}"/></clipPath><clipPath id="above"><rect width="512" height="{H}"/></clipPath>
<linearGradient id="fallg" x1="0" y1="{H}" x2="0" y2="512" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity=".22"/></linearGradient>
<mask id="fall"><rect y="{H}" width="512" height="{512-H}" fill="url(#fallg)"/></mask>
<radialGradient id="vig" cx=".5" cy=".46" r=".74"><stop offset=".55" stop-color="#04020a" stop-opacity="0"/><stop offset="1" stop-color="#04020a" stop-opacity=".88"/></radialGradient>
{GRADS}</defs><rect width="512" height="512" fill="#080410"/>
<g id="world" clip-path="url(#above)">{sky}{world}</g>{floor}<rect width="512" height="512" fill="url(#vig)"/></svg>'''


def lin(id, *stops, x2=0, y2=1):
    return f'<linearGradient id="{id}" x1="0" y1="0" x2="{x2}" y2="{y2}">' + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops) + "</linearGradient>"

def rad(id, *stops, cx=.36, cy=.32, r=.8):
    return f'<radialGradient id="{id}" cx="{cx}" cy="{cy}" r="{r}">' + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops) + "</radialGradient>"

GRADS = (lin("sun", (0, "#fff3b8"), (.42, "#ffb14a"), (.75, "#ff4d6a"), (1, "#e0148c")) + lin("moon", (0, "#ffffff"), (1, "#8fd8ff"), x2=1)
    + lin("chip", (0, "#3a2146"), (1, "#0c0614"), x2=1) + lin("die", (0, "#ffcf6b"), (1, "#ff4d6a"), x2=1) + rad("planet", (0, "#c9fff0"), (.3, "#25e6b4"), (.65, "#0b5f7a"), (1, "#0a0a2e"))
    + lin("tri", (0, "#ff5a3c"), (1, "#c4004e")) + lin("claw", (0, "#f2ffd0"), (.5, "#5dff5a"), (1, "#0a9a4a")) + lin("blade", (0, "#ffffff"), (.5, "#c9b8ff"), (1, "#7a3dff")))


def nightride():
    cuts = "".join(f'<rect y="{212+i*17}" width="512" height="{3+i*1.9:.1f}" fill="#000"/>' for i in range(7))
    sun = (glow(256, 206, 100, 100, "#ff8a3c", .8) + f'<mask id="cut"><rect width="512" height="512" fill="#fff"/>{cuts}</mask><circle cx="256" cy="206" r="108" fill="url(#sun)" mask="url(#cut)"/>')
    frame = beam("M-14,380L256,26L526,380", "#ff1f4e", 6)
    far = beam("M40,-10L120,128M472,-10L392,128", "#ff2bd0", 4)
    palms = palm(52, 196, .5, "#ff4db8", 1) + palm(104, 138, -.3, "#ff4db8", 2) + palm(8, 150, .6, "#ff4db8", 5) + palm(462, 204, -.5, "#ff4db8", 3) + palm(410, 140, .3, "#ff4db8", 4) + palm(506, 150, -.6, "#ff4db8", 6)
    return scene(sun + far + frame + ridge(3, H, 74, "#2a0f52", "#c45cff", dip=.75) + palms, "#ff5a2e", "#e0126e", "#3038ff", "#ff2bb0", 1)


def chillsynth():
    moon = glow(262, 150, 90, 90, "#8fd8ff", .75) + '<path d="M292,62a94,94 0 1 0 58,152a80,80 0 1 1 -58,-152Z" fill="url(#moon)"/>'
    wave = lambda y, a, l, ph: [(x, y + a*math.sin(x/l+ph) + a*.35*math.sin(x/(l*.43)+ph*2)) for x in range(-10, 530, 5)]
    sea = f'<rect y="300" width="512" height="212" fill="#0a1440"/>' + glow(262, 330, 60, 50, "#7fd4ff", .7)
    for i, (y, c, f, o) in enumerate([(306, "#6fe9ff", "#1a3f9a", 1), (346, "#4d9dff", "#152c7a", 1), (390, "#8a6bff", "#15175a", 1), (438, "#ff4de0", "#120c3a", 1), (484, "#b43dff", "#0a0620", .8)]):
        p = wave(y, 8+i*2.6, 40+i*9, i*1.9)
        sea += f'<path d="{path(p + [(530, 520), (-10, 520)])}" fill="{f}"/>' + beam(path(p, False), c, 2.4+i*.5, halo=.7, core=.8*o)
        if i < 4:
            r = random.Random(i); sea += "".join(f'<path d="M{262+r.uniform(-1,1)*(26+i*16):.0f},{y+15+k*7:.0f}h{r.uniform(12, 34):.0f}" stroke="#d6f4ff" stroke-width="2" stroke-linecap="round" opacity="{.65-i*.12:.2f}"/>' for k in range(3))
    hills = ridge(8, 316, 78, "#0c1238", "#5b9dff", dip=.7).replace(str(H+2), "330")
    return scene(beam("M-10,330L256,18L522,330", "#4d6bff", 4, halo=.8) + moon + hills, "#2fa8ff", "#3340e8", "#7a1fd0", "#6fe9ff", 2, floor=sea, cy=170)


def datawave():
    c, pins = (256, 196), ""
    for i in range(6):
        o = -62 + i*24.8
        for sx, sy in ((1, 0), (-1, 0), (0, -1)):
            bend = o*1.9
            if sx: pins += f"M{256+sx*84},{196+o:.0f}h{sx*22}L{256+sx*(130+abs(o)*.25):.0f},{196+bend:.0f}H{256+sx*300}"
            else: pins += f"M{256+o:.0f},112v-20L{256+bend:.0f},{76-abs(o)*.12:.0f}V-20"
        pins += f"M{256+o:.0f},280V{H}"
    chip = (glow(*c, 90, 90, "#ffb14a", .7) + beam(pins, "#ffae2e", 3, halo=.7) + '<rect x="172" y="112" width="168" height="168" rx="12" fill="url(#chip)"/>' + beam("M184,112H328a12,12 0 0 1 12,12V268a12,12 0 0 1 -12,12H184a12,12 0 0 1 -12,-12V124a12,12 0 0 1 12,-12Z", "#ff3d8a", 5)
            + '<rect x="206" y="146" width="100" height="100" rx="6" fill="url(#die)"/><path d="M206,146h100l-100,100Z" fill="#fff" opacity=".16"/>' + beam("M216,196H234L245,170L262,224L274,196H296", "#ffffff", 4, halo=.5) + '<circle cx="188" cy="128" r="4" fill="#ffcf6b"/>')
    return scene(chip + skyline(5, "#ffc65c", "#ff6a5c"), "#ff8f1f", "#c41f6a", "#5a1fd0", "#ffae2e", 3)


def spacesynth():
    band = lambda half: "".join(f'<path d="M{256-a},200A{a},{a*.24:.0f} 0 0 {half} {256+a},200" fill="none" stroke="{c}" stroke-width="{w}" opacity="{o}"/>' for a, w, c, o in ((150, 9, "#ff4de0", .95), (168, 13, "#b46bff", .8), (188, 7, "#5de8ff", .9)))
    ring = lambda half: f'<g transform="rotate(-18 256 200)"><g filter="url(#b4)" opacity=".8">{band(half)}</g>{band(half)}</g>'
    bands = "".join(f'<path d="M140,{y}Q256,{y+34} 372,{y-14}" stroke="{c}" stroke-width="{w}" fill="none" opacity=".3"/>' for y, w, c in ((146, 10, "#fff"), (182, 18, "#063a5a"), (222, 9, "#c9fff0"), (250, 16, "#04203a")))
    planet = glow(236, 180, 110, 110, "#25e6b4", .6) + ring(1) + f'<clipPath id="disc"><circle cx="256" cy="200" r="104"/></clipPath><circle cx="256" cy="200" r="104" fill="url(#planet)"/><g clip-path="url(#disc)" transform="rotate(-18 256 200)">{bands}</g>' + ring(0)
    moon = glow(346, 48, 18, 18, "#ff9de8", .7) + '<circle cx="346" cy="48" r="14" fill="#ffd0f2"/>'
    return scene(beam("M-20,300L150,-10M532,300L362,-10", "#1effc0", 4, halo=.8) + planet + moon + ridge(21, H, 96, "#0a2348", "#4dffd8", dip=.6) + ridge(12, H, 58, INK, "#1effc0", dip=.4, step=26), "#12c9a0", "#1560d8", "#8a1fd8", "#35ffd0", 4)


def darksynth():
    core = (glow(256, 176, 90, 80, "#ff2a3c", .9) + f'<path d="{down(64, 160)}" fill="url(#tri)"/>' + beam(down(64, 160), "#ff5a4a", 5) + beam(down(122, 166), "#ff1f8f", 6) + beam(down(192, 174), "#ff1030", 8))
    slabs = f'<path d="M-10,{H+2}V120L92,{H+2}Z" fill="#14041a"/><path d="M522,{H+2}V120L420,{H+2}Z" fill="#14041a"/><path d="M-10,120L92,{H}M522,120L420,{H}" stroke="#ff1f8f" stroke-width="1.8" opacity=".8"/>'
    return scene(core + slabs + ridge(31, H, 92, "#2a0420", "#ff2a6a", dip=.8, step=26) + ridge(17, H, 54, INK, "#ff1030", dip=.5, step=20), "#e00a24", "#8a0038", "#3a0a8a", "#ff1f4e", 5)


def horrorsynth():
    marks = ((146, 96, 318, 24), (216, 40, 366, 31), (290, 36, 362, 31), (362, 92, 312, 24))
    slash = lambda x, t, b, w: f"M{x+46},{t}Q{x+18-w},{(t+b)/2} {x-46},{b}Q{x+w},{(t+b)/2+14} {x+46},{t}Z"
    claws = "".join(f'<path d="{slash(*m)}" fill="none" stroke="#2bff5a" stroke-width="20" opacity=".7" filter="url(#b16)"/>' for m in marks)
    claws += "".join(f'<path d="{slash(*m)}" fill="url(#claw)" stroke="#7dff7a" stroke-width="2.5" stroke-linejoin="round"/>' for m in marks)
    trees = dead_tree(44, 250, 3) + dead_tree(470, 262, 8, -1) + dead_tree(108, 130, 5) + dead_tree(408, 120, 6, -1)
    fog = glow(256, 372, 250, 16, "#3dff8a", .55)
    return scene(claws + ridge(41, H, 52, "#06281e", "#3dff7a", dip=.5) + trees + fog, "#12a83c", "#0a5a4a", "#5a14b8", "#3dff6a", 6, cy=190)


def ebsm():
    y = 190
    def blade(a, r1=44, r2=122):
        p = [polar(r1, a-30, 256, y), polar(r2, a-30, 256, y), polar(r2, a+30, 256, y), polar(r1, a+30, 256, y)]
        return "M%.1f,%.1fL%.1f,%.1f" % (*p[0], *p[1]) + "A%d,%d 0 0 1 %.1f,%.1f" % (r2, r2, *p[2]) + "L%.1f,%.1f" % p[3] + "A%d,%d 0 0 0 %.1f,%.1fZ" % (r1, r1, *p[0])
    blades = "".join(blade(a) for a in (-90, 30, 150))
    reactor = (glow(256, y, 110, 110, "#b49dff", .7) + f'<circle cx="256" cy="{y}" r="150" fill="#0b0618" opacity=".72"/>' + beam(circle(256, y, 150), "#8a4dff", 7) + beam(circle(256, y, 134), "#ff3de0", 2.5, halo=.5)
               + f'<path d="{blades}" fill="#b49dff" opacity=".7" filter="url(#b16)"/><path d="{blades}" fill="url(#blade)" stroke="#fff" stroke-width="2"/>' + f'<circle cx="256" cy="{y}" r="24" fill="#ff3de0"/>' + beam(circle(256, y, 24), "#ff3de0", 5, fill="#ffd0f8"))
    return scene(beam("M-10,120L120,-10M522,120L392,-10", "#8a4dff", 4) + reactor + skyline(9, "#ff6be8", "#b49dff", chimneys=True, low=28, high=96), "#8a5cff", "#5a1fd8", "#c41fa0", "#a87dff", 7, cy=180)


COVERS = {f.__name__: f for f in (nightride, chillsynth, datawave, spacesynth, darksynth, horrorsynth, ebsm)}


def export(key):
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "c.html").write_text(f'<body style="margin:0;background:#000">{COVERS[key]()}')
        subprocess.run(["google-chrome", "--headless=new", f"--user-data-dir={tmp}/p", "--hide-scrollbars", f"--window-size={SIZE},{SIZE}",
                        f"--screenshot={tmp}/c.png", f"file://{tmp}/c.html"], check=True, capture_output=True, timeout=60)
        Image.open(tmp / "c.png").convert("RGB").save(RES / f"cover_{key}.webp", quality=92, method=6)
    return key


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        print(*pool.map(export, sys.argv[1:] or COVERS))
