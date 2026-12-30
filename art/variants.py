#!/usr/bin/env python3
"""Generates the neon station covers as SVG, plus a page to compare them.

    python3 art/variants.py     ->  art/out/<station>-<a..d>.svg and art/out/index.html
"""
import math, random
from pathlib import Path

OUT = Path(__file__).parent / "out"
P = lambda pts, close=True: "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + ("Z" if close else "")
circ = lambda x, y, r: f"M{x-r},{y}a{r},{r} 0 1,0 {2*r},0a{r},{r} 0 1,0 {-2*r},0Z"
ell = lambda x, y, a, b: f"M{x-a},{y}a{a},{b} 0 1,0 {2*a},0a{a},{b} 0 1,0 {-2*a},0Z"
rect = lambda x, y, w, h, r=0: (f"M{x+r},{y}h{w-2*r}a{r},{r} 0 0 1 {r},{r}v{h-2*r}a{r},{r} 0 0 1 {-r},{r}"
                                f"h{-(w-2*r)}a{r},{r} 0 0 1 {-r},{-r}v{-(h-2*r)}a{r},{r} 0 0 1 {r},{-r}Z")
polar = lambda r, deg, x=256, y=256: (x + r*math.cos(math.radians(deg)), y + r*math.sin(math.radians(deg)))
poly = lambda n, r, start=-90, x=256, y=256: P([polar(r, start+i*360/n, x, y) for i in range(n)])


def neon(d, color, w=6, fill="none", core="#fff", extra=""):
    """A glass tube: wide halo, tight halo, coloured tube, near-white core."""
    a = f'd="{d}" stroke-linecap="round" stroke-linejoin="round" {extra}'
    return (f'<path {a} fill="none" stroke="{color}" stroke-width="{w*2.6}" opacity=".55" filter="url(#wide)"/>'
            f'<path {a} fill="{fill}" stroke="{color}" stroke-width="{w*1.5}" filter="url(#tight)"/>'
            f'<path {a} fill="none" stroke="{color}" stroke-width="{w}"/>'
            f'<path {a} fill="none" stroke="{core}" stroke-width="{w*.38}" opacity=".85"/>')


def scene(body, tint, grid=None, horizon=372, seed=1, stars=True):
    rnd = random.Random(seed)
    s = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs>
<filter id="wide" x="-50%" y="-50%" width="200%" height="200%" filterUnits="objectBoundingBox"><feGaussianBlur stdDeviation="15"/></filter>
<filter id="tight" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b0220"/><stop offset=".72" stop-color="#2a0a4a"/><stop offset="1" stop-color="#0d0220"/></linearGradient>
<radialGradient id="tint" cx=".5" cy=".5" r=".62"><stop offset="0" stop-color="{tint}" stop-opacity=".42"/><stop offset="1" stop-color="{tint}" stop-opacity="0"/></radialGradient>
<linearGradient id="fade" x1="0" y1="{horizon}" x2="0" y2="512" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{grid or tint}" stop-opacity=".25"/><stop offset="1" stop-color="{grid or tint}" stop-opacity=".95"/></linearGradient>
<linearGradient id="sun" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe45c"/><stop offset=".55" stop-color="#ff5b8a"/><stop offset="1" stop-color="#d400ff"/></linearGradient>
</defs><rect width="512" height="512" fill="url(#bg)"/><rect width="512" height="512" fill="url(#tint)"/>''']
    if stars:
        s += [f'<circle cx="{rnd.random()*512:.0f}" cy="{rnd.random()*horizon*.9:.0f}" r="{.7+rnd.random()*1.4:.1f}" fill="#fff" opacity="{.3+rnd.random()*.6:.2f}"/>' for _ in range(55)]
    if grid:
        lines = "".join(f"M{256+i*24},{horizon}L{256+i*120},512" for i in range(-14, 15))
        lines += "".join(f"M0,{horizon+(512-horizon)*(i/6)**2:.1f}H512" for i in range(0, 7))
        s.append(f'<rect y="{horizon}" width="512" height="{512-horizon}" fill="#0d0220"/><path d="{lines}" stroke="url(#fade)" stroke-width="2.2" fill="none"/>'
                 f'<path d="M0,{horizon}H512" stroke="{grid}" stroke-width="7" filter="url(#tight)"/><path d="M0,{horizon}H512" stroke="#fff" stroke-width="1.5" opacity=".8"/>')
    return "".join(s) + body + "</svg>"


def sun(cy, r, bottom):
    cuts = "".join(f'<rect x="0" y="{cy+i*r*.17:.1f}" width="512" height="{3+i*2.2:.1f}" fill="#000"/>' for i in range(0, 7))
    return (f'<mask id="m"><rect width="512" height="{bottom}" fill="#fff"/>{cuts}</mask>'
            f'<g mask="url(#m)"><circle cx="256" cy="{cy}" r="{r+8}" fill="#ff3d9a" opacity=".6" filter="url(#wide)"/><circle cx="256" cy="{cy}" r="{r}" fill="url(#sun)"/></g>')


PINK, VIO, CYAN, BLUE, AMBER, TEAL, HOT, RED, GREEN, ICE = "#ff3df2", "#a64dff", "#35e6ff", "#5b9dff", "#ffc23d", "#1effc0", "#ff1f8f", "#ff2b4e", "#3dff5a", "#dfe6ff"
D = "#0d0220"
V = {}

# ---- Nightride
palm = lambda x, y, s, f: neon(
    f"M{x},{y}q{f*14*s},{-60*s} {f*4*s},{-130*s}" + "".join(
        f"M{x+f*4*s},{y-130*s}q{dx*.5*s},{(dy-26)*s} {dx*s},{dy*s}" for dx, dy in [(-62, 14), (-48, -22), (-12, -48), (40, -32), (62, 6), (34, 34), (-34, 36)]), CYAN, 5)
car = (neon("M150,372L158,322Q160,308 176,304L196,300L218,262Q222,256 232,256H280Q290,256 294,262L316,300L336,304Q352,308 354,322L362,372Z", PINK, 6, D)
       + neon("M206,300H306M224,268H288L302,296H210Z", CYAN, 3.5) + neon("M168,326H216M296,326H344", RED, 9) + neon("M226,344H286M160,372V392H192V372M320,372V392H352V372", PINK, 5, D))
V["nightride"] = ("Nightride FM", [
    ("Neon sunset", scene(sun(250, 128, 372) + neon(f"M{256-128},250a128,128 0 0 1 256,0", "#ff8a3d", 4), "#c400ff", PINK)),
    ("Outrun car", scene(sun(222, 120, 372) + car, "#c400ff", PINK)),
    ("Palms", scene(sun(240, 112, 372) + palm(118, 372, 1.35, 1) + palm(398, 372, 1.15, -1), "#c400ff", PINK)),
    ("Night highway", scene(sun(262, 84, 330) + neon("M-10,330L70,232L112,282L160,206L226,330M286,330L350,214L398,280L442,224L522,330", VIO, 5, D)
        + f'<path d="M240,330H272L420,512H92Z" fill="{D}"/>' + neon("M240,330L92,512M272,330L420,512", PINK, 6) + neon("M256,346V362M256,382V410M256,436V480", CYAN, 6), "#c400ff", VIO, 330)),
])

# ---- Chillsynth
wave = lambda y, a, l, ph: P([(x, y + a*math.sin(x/l+ph)) for x in range(-10, 530, 6)], False)
reels = "".join(circ(x, 246, 30) + "".join("M%.1f,%.1fL%.1f,%.1f" % (*polar(12, a, x, 246), *polar(22, a, x, 246)) for a in range(0, 360, 60)) for x in (196, 316))
V["chillsynth"] = ("Chillsynth FM", [
    ("Moon over waves", scene(neon("M300,92a92,92 0 1 0 62,150a78,78 0 1 1 -62,-150Z", ICE, 6) + "".join(neon(wave(330+i*42, 13+i*2, 46+i*6, i*1.7), c, 5) for i, c in enumerate([CYAN, BLUE, VIO, PINK])), "#2f7dff")),
    ("Cassette", scene(neon(rect(92, 150, 328, 212, 20), CYAN, 7, D) + neon(rect(124, 176, 264, 128, 10), BLUE, 4) + neon(reels, PINK, 5) + neon("M226,246H286M160,362L178,322H334L352,362", CYAN, 5), "#2f7dff")),
    ("Headphones", scene(neon("M126,290V256a130,130 0 0 1 260,0V290", CYAN, 9) + neon(rect(104, 272, 52, 104, 20) + rect(356, 272, 52, 104, 20), PINK, 7, D) + neon("M206,300V340M231,280V360M256,300V340M281,266V374M306,300V340", BLUE, 6), "#2f7dff")),
    ("Lake at night", scene(neon(circ(256, 170, 62), ICE, 6) + neon("M232,318L338,206L392,262L440,222L522,318", CYAN, 5, D) + neon("M-10,318L84,214L140,268L214,176L300,318", CYAN, 5, D) + neon("M-10,318H522", BLUE, 5)
        + neon("M196,350H316M168,380H252M280,380H352M206,410H306M232,440H282", ICE, 5), "#2f7dff")),
])

# ---- Datawave
bars = [2, 4, 3, 6, 9, 5, 10, 7, 9, 4, 6, 3, 1]
osc = P([(96+i*2, 246 + 78*math.sin(i/9)*math.exp(-((i-80)/42)**2)*(1+.35*math.sin(i/2.3))) for i in range(161)], False)
traces = "".join(f"M{x},172V{128-(i%2)*26}M{x},340V{384+(i%2)*26}M172,{x}H{128-(i%2)*26}M340,{x}H{384+(i%2)*26}" for i, x in enumerate((200, 237, 275, 312)))
dots = "".join(circ(*c, 6) for i, x in enumerate((200, 237, 275, 312)) for c in ((x, 122-(i%2)*26), (x, 390+(i%2)*26), (122-(i%2)*26, x), (390+(i%2)*26, x)))
V["datawave"] = ("Datawave FM", [
    ("Oscilloscope", scene(neon(rect(76, 128, 360, 236, 26), PINK, 6, D) + '<path d="M76,246H436M166,128V364M256,128V364M346,128V364M76,187H436M76,305H436" stroke="#ffc23d" opacity=".22" stroke-width="2"/>' + neon(osc, AMBER, 6), "#ff9a1f")),
    ("Equalizer", scene("".join(neon("".join(f"M{76+i*30-9},{372-14-j*24}h18" for j in range(h)), [AMBER, "#ff8a3d", PINK][0 if h < 5 else 1 if h < 8 else 2], 9, core="#fff4d6") for i, h in enumerate(bars)), "#ff9a1f", AMBER)),
    ("Microchip", scene(neon(traces, AMBER, 5) + neon(dots, PINK, 4, D) + neon(rect(172, 172, 168, 168, 14), AMBER, 7, D) + neon("M204,256H228L240,222L262,290L276,256H308", CYAN, 6), "#ff9a1f")),
    ("Floppy disk", scene(neon("M128,120H352L392,160V392H120V128Z", AMBER, 7, D) + neon("M184,120V204H328V120M284,136V188", PINK, 5) + neon("M160,392V264H352V392", CYAN, 5) + neon("M188,300H324M188,332H290", AMBER, 5), "#ff9a1f")),
])

# ---- Spacesynth
ring = lambda half: f'<g transform="rotate(-20 256 236)">{neon(f"M66,236a190,50 0 0 {half} 380,0", PINK, 7)}</g>'
planet = ring(1) + neon(circ(256, 236, 104), TEAL, 7, "#0a2433") + neon("M164,204Q256,236 350,196M156,250Q256,284 356,244M182,304Q256,322 322,304", TEAL, 3) + ring(0)
V["spacesynth"] = ("Spacesynth FM", [
    ("Ringed planet", scene(planet, "#00c79a", seed=4)),
    ("Rocket", scene('<g transform="rotate(35 256 256)">' + neon("M256,84Q318,150 306,300H206Q194,150 256,84Z", TEAL, 7, D) + neon(circ(256, 196, 26), PINK, 6) + neon("M206,236L160,316L206,300M306,236L352,316L306,300", CYAN, 6, D)
        + neon("M228,318Q232,372 256,420Q280,372 284,318", AMBER, 7) + '</g>', "#00c79a", seed=5)),
    ("Flying saucer", scene(f'<path d="M196,250L120,430H392L316,250Z" fill="{TEAL}" opacity=".2" filter="url(#tight)"/>' + neon("M196,256L128,410M316,256L384,410", TEAL, 4) + neon("M190,196a66,70 0 0 1 132,0", CYAN, 6, D)
        + neon(ell(256, 218, 150, 40), PINK, 7, D) + neon(circ(170, 220, 7) + circ(227, 230, 7) + circ(285, 230, 7) + circ(342, 220, 7), AMBER, 4), "#00c79a", TEAL, 420, seed=6)),
    ("Orbits", scene('<g transform="rotate(-24 256 256)">' + "".join(neon(ell(256, 256, a, a*.42), c, 4) for a, c in ((88, PINK), (142, TEAL), (200, VIO))) + neon(circ(344, 256, 11), PINK, 5, D) + neon(circ(150, 226, 16), TEAL, 6, D) + neon(circ(388, 193, 13), CYAN, 5, D)
        + '</g>' + neon(circ(256, 256, 36), AMBER, 7, "#6b2a00"), "#00c79a", seed=7)),
])

# ---- Darksynth
skull = (neon("M256,96C168,96 128,156 132,222C134,262 152,280 172,292L176,342H336L340,292C360,280 378,262 380,222C384,156 344,96 256,96Z", HOT, 7, D) + neon("M170,218Q206,190 236,224Q226,264 192,262Q168,250 170,218ZM342,218Q306,190 276,224Q286,264 320,262Q344,250 342,218Z", RED, 6, "#4a0018")
         + neon("M256,262L240,296H272Z", HOT, 5) + neon("M206,318V372Q256,394 306,372V318M231,326V378M256,326V382M281,326V378", HOT, 5))
star = P([polar(142, 90+i*144) for i in range(5)])
V["darksynth"] = ("Darksynth", [
    ("Neon triangles", scene("".join(neon(poly(3, r, 90, y=214), c, w) for r, c, w in ((172, HOT, 8), (116, VIO, 6), (60, RED, 6))), "#ff0050", HOT, 400)),
    ("Skull", scene(skull, "#ff0050")),
    ("Pentagram", scene(neon(circ(256, 256, 164), VIO, 6) + neon(star, RED, 7), "#ff0050")),
    ("Lightning", scene(neon(poly(3, 178, 90, y=214), VIO, 7) + neon("M284,92L196,236H250L222,356L320,200H264Z", HOT, 7, "#3a0020"), "#ff0050", HOT, 400)),
])

# ---- Horrorsynth
claw = "".join(f"M{x+44},{t}Q{x+24},256 {x-44},{b}Q{x-10},256 {x+44},{t}Z" for x, t, b in ((156, 140, 356), (222, 92, 412), (290, 92, 412), (356, 140, 356)))
holes = "".join(circ(x, y, 6) for x, y in ((256, 150), (226, 164), (286, 164), (226, 330), (256, 344), (286, 330), (204, 298), (308, 298)))
bat = "M256,214L242,190L238,216Q196,170 96,176Q134,206 132,250Q172,226 196,262Q226,246 256,306Q286,246 316,262Q340,226 380,250Q378,206 416,176Q316,170 274,216L270,190Z"
V["horrorsynth"] = ("Horrorsynth", [
    ("Claw marks", scene(neon(claw, GREEN, 5, "#0c4a1a"), "#00c832")),
    ("Slasher mask", scene(neon("M256,88C168,88 142,150 146,232C150,320 200,400 256,408C312,400 362,320 366,232C370,150 344,88 256,88Z", GREEN, 7, D) + neon("M176,214Q206,196 232,222Q222,250 194,246Q176,236 176,214ZM336,214Q306,196 280,222Q290,250 318,246Q336,236 336,214Z", PINK, 6, "#3a0036")
        + neon(holes, GREEN, 3) + neon("M256,96V126M176,276L200,268M336,276L312,268", RED, 6), "#00c832")),
    ("Bat and moon", scene(neon(circ(256, 226, 140), VIO, 6, "#1d0a3a") + neon(bat, GREEN, 6, "#052410"), "#00c832", GREEN, 410)),
    ("The eye", scene(neon("M72,256Q256,96 440,256Q256,416 72,256Z", GREEN, 7, D) + neon(circ(256, 256, 72), PINK, 6) + neon("M256,192Q284,256 256,320Q228,256 256,192Z", GREEN, 6, "#0c4a1a")
        + neon("M150,166L132,134M204,138L194,102M256,128V90M308,138L318,102M362,166L380,134", GREEN, 5), "#00c832")),
])

# ---- EBSM
gear = P([polar(r, a) for i in range(10) for a, r in ((i*36-11, 128), (i*36-8, 168), (i*36+8, 168), (i*36+11, 128))])
def blade(a, r1=48, r2=158):
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = polar(r1, a-30), polar(r2, a-30), polar(r2, a+30), polar(r1, a+30)
    return f"M{x1:.1f},{y1:.1f}L{x2:.1f},{y2:.1f}A{r2},{r2} 0 0 1 {x3:.1f},{y3:.1f}L{x4:.1f},{y4:.1f}A{r1},{r1} 0 0 0 {x1:.1f},{y1:.1f}Z"
V["ebsm"] = ("EBSM", [
    ("Neon gear", scene(neon(gear, ICE, 6, D) + neon(circ(256, 256, 92), VIO, 5) + neon("M274,186L222,266H254L238,328L294,242H260Z", PINK, 6, "#3a0036"), "#8a7dff")),
    ("Subwoofer", scene(neon(rect(100, 100, 312, 312, 28), VIO, 7, D) + neon(circ(256, 256, 130), ICE, 7) + neon(circ(256, 256, 88), PINK, 5) + neon(circ(256, 256, 36), ICE, 6, "#2a1a55") + neon("".join(circ(x, y, 7) for x in (130, 382) for y in (130, 382)), ICE, 4), "#8a7dff")),
    ("Reactor", scene(neon(circ(256, 256, 184), VIO, 6) + neon("".join(blade(a) for a in (-90, 30, 150)), ICE, 6, "#241a4a") + neon(circ(256, 256, 24), PINK, 6), "#8a7dff")),
    ("Gas mask", scene(neon("M256,92C166,92 132,160 138,238C142,292 176,322 206,334H306C336,322 370,292 374,238C380,160 346,92 256,92Z", ICE, 7, D) + neon(circ(200, 218, 40) + circ(312, 218, 40), PINK, 7, "#3a0036")
        + neon(circ(256, 346, 54), ICE, 7, D) + neon("M226,330H286M220,346H292M226,362H286", VIO, 5) + neon("M138,216L92,196M374,216L420,196", ICE, 6), "#8a7dff")),
])

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    rows = []
    for key, (label, variants) in V.items():
        cells = []
        for letter, (name, svg) in zip("ABCD", variants):
            file = f"{key}-{letter.lower()}.svg"
            (OUT / file).write_text(svg)
            cells.append(f'<label><input type="radio" name="{label}" value="{letter}"><img src="{file}" alt=""><span><b>{letter}</b> {name}</span></label>')
        rows.append(f"<section><h2>{label}</h2><div>{''.join(cells)}</div></section>")
    (OUT / "index.html").write_text('''<!doctype html><meta charset="utf-8"><title>Nightride covers</title><style>
body{margin:0;padding:32px 32px 110px;background:linear-gradient(#2a0a4a,#0b0220) fixed;color:#fff;font:16px system-ui;max-width:1180px;margin:auto}
h1{font-size:24px}h2{font-size:18px;margin:32px 0 12px}section div{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
label{cursor:pointer}input{position:absolute;opacity:0}img{width:100%;display:block;border-radius:14px;outline:3px solid transparent;outline-offset:3px}
input:checked+img{outline-color:#ff3df2}input:focus-visible+img{outline-color:#35e6ff}span{display:block;margin-top:9px;color:#d9cdee}
footer{position:fixed;inset:auto 0 0;padding:16px 32px;background:#14042b;border-top:1px solid #5a2a8a;display:flex;gap:16px;align-items:center}
output{flex:1;user-select:all}button{font:inherit;padding:9px 18px;border:0;border-radius:9px;background:#ff3df2;color:#1a0030;font-weight:600;cursor:pointer}</style>
<h1>Pick a cover for each station</h1>''' + "".join(rows) + '''<footer><output>Nothing picked yet</output><button>Copy picks</button></footer><script>
const o=document.querySelector("output"),b=document.querySelector("button")
onchange=()=>{o.textContent=[...document.querySelectorAll("input:checked")].map(i=>i.name+": "+i.value).join(", ")}
b.onclick=async()=>{try{await navigator.clipboard.writeText(o.textContent);b.textContent="Copied"}catch{getSelection().selectAllChildren(o);b.textContent="Press Ctrl+C"}setTimeout(()=>b.textContent="Copy picks",1500)}</script>''')
    print(sum(len(v) for _, v in V.values()), "covers in", OUT)
