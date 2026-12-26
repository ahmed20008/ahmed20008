"""Draws every image in the README.

    pip install fonttools uharfbuzz
    python assets/build.py

Change the lists right below, run it again, commit the SVGs.
Text is turned into outlines, so nothing depends on fonts or outside servers.
"""
import math
import random
import re
import tempfile
import urllib.request
from pathlib import Path

import uharfbuzz as hb

# ---------------------------------------------------------------- edit me

NAME = "AHMED"  # letters available: A H M E D
FLOOR_LEFT, FLOOR_RIGHT = "Muhammad Ahmed", "Full stack developer"

# plates on the bar, from the collar outwards
BAR_LEFT = ["Next.js", "React", "TypeScript", "Tailwind"]
BAR_RIGHT = ["NestJS", "Node.js", "Postgres", "Docker"]

# piles on the gym floor, bottom plate first
PILES = {
    "Front end": ["Next.js", "React", "TypeScript", "JavaScript", "Redux", "Tailwind",
                  "Sass", "Bootstrap", "Chart.js", "CSS", "HTML"],
    "Back end": ["NestJS", "Node.js", "Express", "Python", "Kafka", "PHP", "C++"],
    "Data": ["PostgreSQL", "MongoDB", "MySQL", "SQL Server", "MariaDB", "Redis", "Firebase"],
    "Vision and ML": ["PyTorch", "TensorFlow", "OpenCV", "pandas"],
    "Ship it": ["AWS", "Docker", "Jest"],
}

# ---------------------------------------------------------------- basics

OUT = Path(__file__).parent
W = 1060
RED, BLUE, YELLOW, GREEN = "#D9272E", "#1B57C4", "#F6B800", "#1C9A57"
CHALK, INK = "#ECEDE9", "#141517"
PLATE = [(RED, CHALK), (BLUE, CHALK), (YELLOW, INK), (GREEN, CHALK)]
THEMES = {
    "light": dict(bg=CHALK, ring="#DFE1DC", ring2="#E6E8E3", ink=INK, top="#34363A", floor="#1B1C1F",
                  soft="#5B5E63", steel=("#8D939B", "#5E646C"), panel=INK),
    "dark": dict(bg="#191B1F", ring="#22252A", ring2="#1E2125", ink=CHALK, top="#3A3E45", floor="#0E0F12",
                 soft="#A4A8AE", steel=("#D3D7DC", "#8E949C"), panel="#08090A"),
}
FONTS = {"cond": "75,800", "tight": "62.5,900", "text": "100,600"}
_fonts = {}


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".").replace("-0", "0") if abs(v) < 0.005 else f"{v:.2f}".rstrip("0").rstrip(".")


def font(key):
    if key not in _fonts:
        cache = Path(tempfile.gettempdir()) / f"readme-archivo-{key}.ttf"
        if not cache.exists():
            axes = FONTS[key]
            req = urllib.request.Request(
                f"https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@{axes}",
                headers={"User-Agent": "Mozilla/4.0"})
            css = urllib.request.urlopen(req).read().decode()
            weight = axes.split(",")[1]
            block = next(b for b in css.split("@font-face") if f"font-weight: {weight}" in b)
            url = re.search(r"https://[^)]+\.ttf", block).group()
            cache.write_bytes(urllib.request.urlopen(url).read())
        face = hb.Face(cache.read_bytes())
        _fonts[key] = (hb.Font(face), face.upem)
    return _fonts[key]


def shape(s, size, key="cond", track=0):
    """Returns ([(glyph id, x)], width) with real kerning."""
    f, upem = font(key)
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(f, buf)
    k, x, out = size / upem, 0, []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        out.append((info.codepoint, x + pos.x_offset * k))
        x += pos.x_advance * k + track
    return out, x - track


def outline(gid, size, key, dx, dy, turn=None):
    f, upem = font(key)
    k, d = size / upem, []

    def p(x, y):
        X, Y = dx + x * k, dy - y * k
        if turn:
            cx, cy, a = turn
            X, Y = cx + (X - cx) * math.cos(a) - (Y - cy) * math.sin(a), cy + (X - cx) * math.sin(a) + (Y - cy) * math.cos(a)
        return f"{X:.1f} {Y:.1f}"

    fn = hb.DrawFuncs()
    fn.set_move_to_func(lambda x, y, _: d.append("M" + p(x, y)))
    fn.set_line_to_func(lambda x, y, _: d.append("L" + p(x, y)))
    fn.set_quadratic_to_func(lambda a, b, x, y, _: d.append(f"Q{p(a, b)} {p(x, y)}"))
    fn.set_cubic_to_func(lambda a, b, c, e, x, y, _: d.append(f"C{p(a, b)} {p(c, e)} {p(x, y)}"))
    fn.set_close_path_func(lambda _: d.append("Z"))
    f.draw_glyph(gid, fn, None)
    return "".join(d)


def text(s, x, y, size, fill, key="cond", anchor="start", track=0, attrs=""):
    glyphs, w = shape(s, size, key, track)
    x0 = x - {"start": 0, "middle": w / 2, "end": w}[anchor]
    d = "".join(outline(g, size, key, x0 + gx, y) for g, gx in glyphs)
    return f'<path fill="{fill}" d="{d}" {attrs}/>'


def lines(rows, x, y, size, fill, key="text", lead=1.3):
    return "".join(text(r, x, y + i * size * lead, size, fill, key) for i, r in enumerate(rows))


def save(name, w, h, title, body, css="", defs=""):
    calm = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
           f"<title>{title}</title><style>{css}{calm}</style><defs>{defs}</defs>{body}</svg>\n")
    (OUT / f"{name}.svg").write_text(re.sub(r"\s+/>", "/>", svg))
    print(f"{name}.svg  {len(svg) / 1024:.0f} KB")


def ease(t):
    return t * t * (3 - 2 * t)


def track_value(points, t):
    """Smooth interpolation through (time, value) pairs."""
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0))
    return points[-1][1]


# ---------------------------------------------------------------- the lift

LOOP, LIFT, CROUCH = 10.0, 186, 150  # seconds, travel of the bar, bar height at rest


def lift_state(t):
    """Height of the bar at the middle and at the plates."""
    mid = track_value([(0, 0), (.7, 0), (1.25, 17), (2.3, 104), (3.75, 116), (4.35, LIFT + 9), (4.7, LIFT - 2),
                       (5.0, LIFT), (7.9, LIFT), (8.42, 0), (LOOP, 0)], t)
    end = track_value([(0, 0), (1.15, 0), (2.4, 92), (3.85, 104), (4.45, LIFT - 4), (4.7, LIFT), (5.0, LIFT),
                       (7.9, LIFT), (8.4, 0), (8.62, 17), (8.84, 0), (8.98, 5), (9.12, 0), (LOOP, 0)], t)
    if 2.3 < t < 3.8:  # sticking point
        shake = math.sin((t - 2.3) * 40) * 2.3 * min(1, (t - 2.3) * 2, (3.8 - t) * 5)
        mid, end = mid + shake, end - shake * .8
    if 4.45 < t < 6.6:  # whip after lockout
        end += 13 * math.sin((t - 4.45) * 13) * math.exp(-(t - 4.45) * 2.1)
    if 8.42 < t < 9.6:
        mid -= 9 * math.sin((t - 8.42) * 19) * math.exp(-(t - 8.42) * 4)
        mid = max(mid, -4)
    return mid, end


def lift_css():
    times = sorted({round(i * .1, 3) for i in range(101)} | {round(2.3 + i * .04, 3) for i in range(38)}
                   | {round(4 + i * .05, 3) for i in range(40)} | {round(7.9 + i * .04, 3) for i in range(32)})
    pts = [(t, *lift_state(t)) for t in times]
    keep = [pts[0]]
    for i in range(1, len(pts) - 1):  # drop frames a straight line already covers
        a, b, c = keep[-1], pts[i], pts[i + 1]
        r = (b[0] - a[0]) / (c[0] - a[0])
        if any(abs(a[j] + (c[j] - a[j]) * r - b[j]) > .25 for j in (1, 2)):
            keep.append(b)
    keep.append(pts[-1])

    def frames(name, rule):
        return f"@keyframes {name}{{" + "".join(
            f"{n(t / LOOP * 100)}%{{transform:{rule(m - e, e)}}}" for t, m, e in keep) + "}"

    up = lambda d, e: f"translateY(calc(({n(-e)}px - {n(d)}px*var(--k))*var(--f,1)))"
    bar = lambda d, e: f"translateY(calc({n(-e)}px - {n(d)}px*var(--k))) skewY(calc({n(d)}deg*var(--s)))"
    side = lambda d, e: f"translateY({n(-e)}px) rotate(calc({n(d)}deg*var(--s)))"
    stem = lambda d, e: f"scaleY(calc({n(e / 100)}*1 + {n(d / 100)}*var(--k) + var(--b)))"
    out = ""
    for name, rule in dict(up=up, bar=bar, side=side, stem=stem).items():
        out += frames(name, rule) + f".{name}{{transform:{rule(0, LIFT)};animation:{name} {LOOP}s linear infinite}}"

    def pct(t):
        return n(t / LOOP * 100)

    for i, t in enumerate((4.95, 5.2, 5.45)):
        out += (f"@keyframes l{i}{{0%,{pct(t)}%{{opacity:0}}{pct(t + .06)}%,{pct(7.95)}%{{opacity:1}}{pct(8.1)}%,to{{opacity:0}}}}"
                f".l{i}{{animation:l{i} {LOOP}s linear infinite}}")
    out += (f"@keyframes dust{{0%,{pct(8.38)}%{{opacity:0;transform:translate(0,0) scale(.2)}}{pct(8.44)}%{{opacity:.9}}"
            f"{pct(9.5)}%,to{{opacity:0;transform:translate(var(--x),var(--y)) scale(1.5)}}}}"
            f".dust{{opacity:0;animation:dust {LOOP}s ease-out infinite}}"
            f"@keyframes sweat{{0%,{pct(2.5)}%{{opacity:0;transform:translate(0,0)}}{pct(2.55)}%{{opacity:1}}"
            f"{pct(3.0)}%{{opacity:1;transform:translate(calc(var(--x)*.6),-26px)}}"
            f"{pct(3.6)}%{{opacity:0;transform:translate(var(--x),46px)}}to{{opacity:0}}}}"
            f".sweat{{opacity:0;animation:sweat {LOOP}s linear infinite}}"
            f"@keyframes thud{{0%,{pct(8.38)}%{{transform:none}}{pct(8.44)}%{{transform:translateY(5px)}}"
            f"{pct(8.52)}%{{transform:translateY(-3px)}}{pct(8.62)}%,to{{transform:none}}}}"
            f".thud{{animation:thud {LOOP}s linear infinite}}"
            f"@keyframes shade{{0%,8%{{transform:none;opacity:.55}}45%,79%{{transform:scaleX(1.25);opacity:.22}}84%,to{{transform:none;opacity:.55}}}}"
            f".shade{{transform:scaleX(1.25);opacity:.22;animation:shade {LOOP}s linear infinite}}")
    return out


S = 37  # stroke of the big letters
H0 = CROUCH - 8  # letter height at rest


def letter(ch):
    """Width, moving cap, (stems: x, start height), (cross pieces: svg, travel), fixed foot."""
    if ch == "A":
        w = 114
        cap = f"M0 66V46A46 46 0 0 1 46 0H{w-46}A46 46 0 0 1 {w} 46V66H{w-S}V{S+12}A12 12 0 0 0 {w-S-12} {S}H{S+12}A12 12 0 0 0 {S} {S+12}V66Z"
        return w, cap, [(0, 0), (w - S, 0)], [(f"M{S-2} -82H{w-S+2}V-50H{S-2}Z", .3)], ""
    if ch == "H":
        w = 114
        cap = f"M0 0H{S}V62H0ZM{w-S} 0H{w}V62H{w-S}Z"
        return w, cap, [(0, 0), (w - S, 0)], [(f"M{S-2} -89H{w-S+2}V-53H{S-2}Z", .5)], ""
    if ch == "M":
        w = 160
        cap = f"M0 112V0H44L{w/2} 58L{w-44} 0H{w}V112H{w-S}V56L{w/2} 112L{S} 56V112Z"
        return w, cap, [(0, 0), (w - S, 0)], [], ""
    if ch == "E":
        w = 98
        cap = f"M0 0H{w}V{S-2}H{S}V62H0Z"
        return w, cap, [(0, 0)], [(f"M{S-2} -88H{w-10}V-54H{S-2}Z", .52)], f"M0 0V-{S-2}H{w}V0Z"
    w = 114  # D
    cap = f"M0 66V0H{w-50}A50 50 0 0 1 {w} 50V66H{w-S}V{S+14}A14 14 0 0 0 {w-S-14} {S}H{S}V66Z"
    foot = f"M0 -66V0H{w-50}A50 50 0 0 0 {w} -50V-66H{w-S}V-{S+14}A14 14 0 0 1 {w-S-14} -{S}H{S}V-66Z"
    return w, cap, [(0, 0), (w - S, 50)], [], foot


def edge_plate(x, w, dia, col, ink, label, size, turn):
    """An Olympic plate seen edge on, centred on y=0."""
    r = dia / 2
    t = text(label, 0, size * .36, size, ink, anchor="middle")
    return (f'<rect x="{n(x)}" y="{-r}" width="{w}" height="{dia}" rx="9" fill="{col}"/>'
            f'<rect x="{n(x)}" y="{-r}" width="{w}" height="{dia}" rx="9" fill="url(#round)"/>'
            f'<path d="M{n(x+5)} {-r+9}V{r-9}" stroke="#fff" stroke-opacity=".28" stroke-width="2.5" stroke-linecap="round"/>'
            f'<g transform="translate({n(x + w/2)} 0) rotate({turn})">{t}</g>')


def hero(theme):
    c = THEMES[theme]
    random.seed(7)
    H, floor, cx = 600, 522, W / 2
    bar_y = floor - CROUCH
    pivot = 414  # distance from the middle to the plates
    puff = "#A9ADAF" if theme == "light" else "#C9CCD0"
    k = lambda x: 1 - ((x - cx) / pivot) ** 2
    slope = lambda x: math.degrees(2 * (x - cx) / pivot ** 2)
    defs = (f'<linearGradient id="steel" x2="0" y2="1"><stop stop-color="{c["steel"][0]}"/><stop offset="1" stop-color="{c["steel"][1]}"/></linearGradient>'
            '<linearGradient id="round" x2="0" y2="1"><stop stop-color="#fff" stop-opacity=".2"/><stop offset=".3" stop-color="#fff" stop-opacity="0"/>'
            '<stop offset=".62" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".34"/></linearGradient>'
            f'<radialGradient id="puff"><stop stop-color="{puff}"/><stop offset=".45" stop-color="{puff}" stop-opacity=".7"/><stop offset="1" stop-color="{puff}" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="glow"><stop stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="lamp" cx=".42" cy=".36"><stop stop-color="#fff"/><stop offset="1" stop-color="#E9E6D6"/></radialGradient>')
    b = f'<rect width="{W}" height="{H}" fill="{c["bg"]}"/>'
    # a giant plate leaning on the back wall
    for r, col in ((500, c["ring2"]), (418, c["ring"]), (392, c["ring2"]), (212, c["ring"]), (186, c["ring2"])):
        b += f'<circle cx="{cx}" cy="{floor - 40}" r="{r}" fill="{col}"/>'
    b += '<g class="thud">'
    b += f'<path d="M0 {floor-9}H{W}V{H+10}H0Z" fill="{c["top"]}"/><path d="M0 {floor+9}H{W}V{H+10}H0Z" fill="{c["floor"]}"/>'
    lw, rw = shape(FLOOR_LEFT, 31)[1], shape(FLOOR_RIGHT, 31)[1]
    for _ in range(300):
        x, y, r = random.uniform(0, W), random.uniform(floor + 13, H - 2), random.uniform(1.2, 3.4)
        if (x < 58 + lw or x > W - 58 - rw) and floor + 20 < y < floor + 66 and 26 < x < W - 26:
            continue
        a = random.uniform(0, 6.28)
        pts = " ".join(f"{x + math.cos(a + i * 2.1) * r * random.uniform(.6, 1.2):.1f},{y + math.sin(a + i * 2.1) * r * random.uniform(.6, 1.2):.1f}" for i in range(3))
        b += f'<polygon points="{pts}" fill="{random.choice([RED, BLUE, YELLOW, GREEN, "#7C8087", "#7C8087", "#7C8087"])}"/>'
    b += text(FLOOR_LEFT, 40, floor + 53, 31, CHALK) + text(FLOOR_RIGHT, W - 40, floor + 53, 31, CHALK, anchor="end")

    # referee lights
    b += f'<rect x="{cx-128}" y="26" width="256" height="84" rx="42" fill="{c["panel"]}"/>'
    for i in range(3):
        x = cx + (i - 1) * 78
        b += (f'<circle cx="{x}" cy="68" r="26" fill="#2C2E33"/><g class="l{i}"><circle cx="{x}" cy="68" r="62" fill="url(#glow)"/>'
              f'<circle cx="{x}" cy="68" r="26" fill="url(#lamp)"/></g>')

    for sx in (-1, 1):
        b += f'<g transform="translate({cx + sx * pivot} {floor})"><ellipse class="shade" rx="88" ry="6.5" fill="#000"/></g>'

    # the name
    parts = [letter(ch) for ch in NAME]
    gap = 13
    x = cx - (sum(p[0] for p in parts) + gap * (len(parts) - 1)) / 2
    for w, cap, stems, cross, foot in parts:
        g = f'<g transform="translate({n(x)} {floor})" fill="{c["ink"]}" style="--k:{k(x + w/2):.3f}">'
        for sx, start in stems:
            g += (f'<g transform="translate({sx} {-start})"><path class="stem" style="--b:{(H0 - 50 - start) / 100:.2f}" d="M0 0V-100H{S}V0Z"/></g>')
        for d, f in cross:
            g += f'<path class="up" style="--f:{f}" d="{d}"/>'
        g += (f'<path d="{foot}"/>' if foot else "")
        g += f'<g class="up"><path transform="translate(0 {-H0})" d="{cap}"/></g></g>'
        b += g
        x += w + gap

    # the bar, in pieces so it can bend
    x0, x1, count = cx - pivot + 60, cx + pivot - 60, 14
    step = (x1 - x0) / count
    for i in range(count):
        mx = x0 + step * (i + .5)
        mark = f'<path d="M-3 -8V8M3 -8V8" stroke="{c["bg"]}" stroke-opacity=".55" stroke-width="2"/>' if i in (3, 10) else ""
        b += (f'<g transform="translate({n(mx)} {bar_y})"><g class="bar" style="--k:{k(mx):.3f};--s:{slope(mx):.4f}">'
              f'<rect x="{n(-step/2 - .6)}" y="-8" width="{n(step + 1.2)}" height="16" fill="url(#steel)"/>{mark}</g></g>')
    widths, dias, sizes = (43, 40, 36, 33), (300, 300, 246, 192), (28, 28, 25, 23)
    for sx, labels in ((-1, BAR_LEFT), (1, BAR_RIGHT)):
        g = f'<rect x="{-101 if sx < 0 else -70}" y="-13" width="171" height="26" rx="5" fill="url(#steel)"/>'
        pos = 72
        g += f'<rect x="{-sx * 72 - 7}" y="-27" width="14" height="54" rx="5" fill="url(#steel)"/>'
        pos -= 9
        for (col, ink), label, w, dia, size in zip(PLATE, labels, widths, dias, sizes):
            left = -pos if sx > 0 else pos - w
            g += edge_plate(left, w, dia, col, ink, label, size, -90 if sx < 0 else 90)
            pos -= w + 2.5
        b += (f'<g transform="translate({cx + sx * pivot} {bar_y})"><g class="side" style="--s:{slope(cx + sx * pivot):.4f}">{g}</g></g>')

    for sx in (-1, 1):
        for i in range(8):
            dx = random.uniform(-90, 90)
            b += (f'<g transform="translate({n(cx + sx*pivot + dx)} {floor-4})"><circle class="dust" r="{random.uniform(18, 40):.0f}" '
                  f'fill="url(#puff)" style="--x:{dx*.9:.0f}px;--y:{random.uniform(-58, -14):.0f}px"/></g>')
        for i, (ox, oy) in enumerate(((318, 252), (300, 232))):
            b += (f'<g transform="translate({cx + sx*ox} {floor-oy})"><path class="sweat" style="--x:{sx*(26+i*20)}px;animation-delay:{i*.35}s" '
                  f'd="M0 -11C5 -3 7 1 7 4A7 7 0 0 1 -7 4C-7 1 -5 -3 0 -11Z" fill="{BLUE if theme == "light" else "#6EA0FF"}"/></g>')
    b += "</g>"
    save(f"hero-{theme}", W, H, "The name AHMED pressing a barbell loaded with Next.js, React, TypeScript, Tailwind, NestJS, Node.js, Postgres and Docker", b, lift_css(), defs)


# ---------------------------------------------------------------- the stack, literally

def piles(theme):
    c = THEMES[theme]
    ph, gap, floor = 45, 3, 640
    H = floor + 72
    col_w = (W - 2 * 30 - 4 * 16) / 5
    b = f'<rect width="{W}" height="{H}" fill="{c["bg"]}"/>'
    b += f'<path d="M0 {floor-9}H{W}V{H}H0Z" fill="{c["top"]}"/><path d="M0 {floor+9}H{W}V{H}H0Z" fill="{c["floor"]}"/>'
    b += text("The full", W - 40, 146, 150, c["ink"], "tight", "end") + text("stack.", W - 40, 278, 150, c["ink"], "tight", "end")
    random.seed(4)
    order = [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2]
    for p, (title, items) in enumerate(PILES.items()):
        mx = 30 + col_w / 2 + p * (col_w + 16)
        b += f'<ellipse cx="{n(mx)}" cy="{floor}" rx="{n(col_w/2+4)}" ry="6" fill="#000" opacity=".4"/>'
        for i, label in enumerate(items):
            w = col_w - i * 4.2 - random.uniform(0, 5)
            y = floor - (i + 1) * ph - i * gap
            col, ink = PLATE[(order[i] + p) % 4]
            off = random.uniform(-3, 3)
            b += (f'<g class="drop" style="animation-delay:{.12 + i*.13 + p*.09:.2f}s"><rect x="{n(mx - w/2 + off)}" y="{y}" width="{n(w)}" height="{ph}" rx="9" fill="{col}"/>'
                  f'<rect x="{n(mx - w/2 + off)}" y="{y}" width="{n(w)}" height="{ph}" rx="9" fill="url(#side)"/>'
                  f'<path d="M{n(mx - w/2 + off + 10)} {y+4.5}H{n(mx + w/2 + off - 10)}" stroke="#fff" stroke-opacity=".3" stroke-width="2.5" stroke-linecap="round"/>'
                  + text(label, mx + off, y + 32, 28, ink, anchor="middle") + "</g>")
        b += text(title, mx, floor + 50, 28, CHALK, anchor="middle")
    css = ("@keyframes drop{0%{opacity:0;transform:translateY(-420px)}20%{opacity:1}62%{transform:none}74%{transform:translateY(-9px)}86%{transform:none}93%{transform:translateY(-2px)}to{opacity:1;transform:none}}"
           ".drop{animation:drop .75s cubic-bezier(.5,0,.8,.6) backwards}")
    defs = ('<linearGradient id="side"><stop stop-color="#000" stop-opacity=".3"/><stop offset=".22" stop-color="#fff" stop-opacity=".1"/>'
            '<stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".32"/></linearGradient>')
    everything = ". ".join(f"{t}: {', '.join(i)}" for t, i in PILES.items())
    save(f"stack-{theme}", W, H, f"Weight plates in five piles. {everything}", b, css, defs)


# ---------------------------------------------------------------- 03:07

def pager():
    H = 470
    night, deep = "#143F96", "#0F3078"
    ys = [404, 398, 402, 392, 396, 380, 386, 352, 330, 262, 236, 168, 150, 92, 60]
    step = (W + 40) / (len(ys) - 1)
    pts = [(-20 + i * step, y) for i, y in enumerate(ys)]
    line = "M" + "L".join(f"{n(x)} {y}" for x, y in pts)
    b = f'<rect width="{W}" height="{H}" fill="{night}"/>'
    for i in range(1, 5):
        b += f'<path d="M0 {i*94}H{W}" stroke="{deep}" stroke-width="3"/>'
    b += f'<path d="{line}L{W+20} {H}L-20 {H}Z" fill="{RED}"/><path d="{line}" fill="none" stroke="#FF8A7A" stroke-width="7" stroke-linejoin="round"/>'
    b += text("You’re on call.", 48, 118, 92, CHALK, "tight")
    b += lines(["03:07. Checkout is throwing 500s", "and it’s getting worse."], 50, 172, 31, CHALK)
    # phone
    px, py, pw, ph = 742, 92, 214, 420
    b += f'<g transform="translate({px + pw/2} {py + ph/2}) rotate(9)"><g class="buzz"><g transform="translate({-pw/2} {-ph/2})">'
    b += (f'<rect x="10" y="12" width="{pw}" height="{ph}" rx="36" fill="#000" opacity=".28"/><rect width="{pw}" height="{ph}" rx="36" fill="{INK}"/>'
          f'<rect x="3" y="3" width="{pw-6}" height="{ph-6}" rx="33" fill="none" stroke="#fff" stroke-opacity=".22" stroke-width="2"/>'
          f'<rect x="11" y="11" width="{pw-22}" height="{ph-22}" rx="26" fill="#1E2026"/><rect x="{pw/2-30}" y="22" width="60" height="15" rx="7.5" fill="#000"/>')
    b += text("03:07", pw / 2, 122, 74, CHALK, "tight", "middle")
    for i, (l1, l2, col) in enumerate((("Checkout", "500s climbing", RED), ("Checkout", "p95 is 11 s", YELLOW), ("Boss", "you up?", BLUE))):
        y = 150 + i * 76
        b += (f'<g class="note" style="animation-delay:{i*.9:.1f}s"><rect x="22" y="{y}" width="{pw-44}" height="66" rx="15" fill="{CHALK}"/>'
              f'<circle cx="44" cy="{y+33}" r="10" fill="{col}"/>' + text(l1, 64, y + 29, 21, INK) + text(l2, 64, y + 52, 20, "#565A61", "cond") + "</g>")
    b += "</g></g></g>"
    for sx, x in ((-1, 696), (1, 1000)):
        for i in range(2):
            b += f'<path class="ring" style="animation-delay:{i*.12}s" d="M{x + sx*i*24} {250 - i*16 - 26}q{sx*18} {40 + i*14} 0 {84 + i*28}" fill="none" stroke="{CHALK}" stroke-width="7" stroke-linecap="round"/>'
    css = ("@keyframes buzz{0%,46%,to{transform:none}3%,11%,19%,27%,35%,43%{transform:translate(-4px,1px) rotate(-1.3deg)}7%,15%,23%,31%,39%{transform:translate(4px,-1px) rotate(1.3deg)}}"
           ".buzz{animation:buzz 2.4s linear infinite}"
           "@keyframes ring{0%,44%{opacity:1}50%,96%{opacity:0}to{opacity:1}}.ring{animation:ring 2.4s linear infinite}"
           "@keyframes note{from{opacity:0;transform:translateY(-18px)}to{opacity:1;transform:none}}.note{animation:note .4s ease-out backwards}")
    save("pager", W, H, "A phone buzzing at 03:07 in front of a rising error chart. You're on call and checkout is down.", b, css)


def verdict(name, col, glow, word, sub):
    H = 230
    b = f'<rect width="{W}" height="{H}" fill="{INK}"/>'
    for i in range(3):
        x = 130 + i * 158
        b += (f'<circle cx="{x}" cy="115" r="66" fill="#2C2E33"/><g class="on" style="animation-delay:{.5+i*.45:.2f}s">'
              f'<circle cx="{x}" cy="115" r="112" fill="url(#g)"/><circle cx="{x}" cy="115" r="66" fill="{col}"/>'
              f'<path d="M{x-40} 96A44 44 0 0 1 {x-14} 74" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="9" stroke-linecap="round"/></g>')
    b += text(word, 570, 122, 108, CHALK, "tight") + text(sub, 573, 172, 30, "#B9BCC1", "text")
    css = "@keyframes on{0%,96%{opacity:0}to{opacity:1}}.on{animation:on .5s linear backwards}"
    defs = f'<radialGradient id="g"><stop offset=".45" stop-color="{glow}" stop-opacity=".5"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>'
    save(name, W, H, f"Three referee lights. {word}. {sub}", b, css, defs)


# ---------------------------------------------------------------- incident agent

def agent():
    H = 540
    x0, x1, y0, y1 = 118, W - 118, 254, 420
    r = (y1 - y0) / 2
    straight, bend = x1 - x0, math.pi * r
    total = 2 * straight + 2 * bend
    path = f"M{x0} {y0}H{x1}A{r} {r} 0 0 1 {x1} {y1}H{x0}A{r} {r} 0 0 1 {x0} {y0}Z"
    top = [("Ingest", 0), ("Triage", .333), ("Investigate", .667), ("Diagnose", 1)]
    low = [("Remediate", .13), ("Verify", .56), ("Postmortem", 1)]
    stations = [(l, x0 + straight * f, y0, straight * f) for l, f in top]
    stations += [(l, x1 - straight * f, y1, straight + bend + straight * f) for l, f in low]
    gate = straight + bend + straight * .13 - 74
    b = f'<rect width="{W}" height="{H}" fill="{YELLOW}"/>'
    b += text("Incident Agent", 48, 130, 104, INK, "tight")
    b += lines(["Takes the 3 AM alert, finds the", "cause, and asks a human before", "it touches anything risky."], 608, 66, 28, INK)
    b += f'<path d="{path}" fill="none" stroke="{INK}" stroke-width="38"/><path d="{path}" fill="none" stroke="{YELLOW}" stroke-width="3" stroke-dasharray="14 16" opacity=".75"/>'

    loop, seg = 13.0, []  # seconds; (time, distance)
    t, d = 0.0, 0.0
    seg.append((t, d))
    hits = {}
    for label, _, _, dist in stations:
        if label == "Remediate":
            t += (gate - d) / 260; d = gate; seg.append((t, d))
            hits["ask"] = t; t += 2.2; seg.append((t, d)); hits["ok"] = t - .5
        t += (dist - d) / 260; d = dist
        seg.append((t, d)); hits[label] = t
        t += .32; seg.append((t, d))
    t += (total - d) / 260; seg.append((t, total))
    k = loop / t
    pct = lambda s: n(s * k / loop * 100)
    css = "@keyframes go{" + "".join(f"{pct(s)}%{{offset-distance:{n(dd / total * 100)}%}}" for s, dd in seg) + "}"
    css += f".go{{offset-path:path('{path}');offset-rotate:0deg;offset-distance:{n(gate / total * 100)}%;animation:go {loop}s linear infinite}}"
    for i, (label, x, y, _) in enumerate(stations):
        h = hits[label]
        b += f'<circle cx="{n(x)}" cy="{y}" r="13" fill="{CHALK}"/><circle class="s{i}" cx="{n(x)}" cy="{y}" r="13" fill="{GREEN}"/>'
        a, z = pct(max(h - .02, 0)), pct(min(h + .02, t))
        css += (f"@keyframes s{i}{{0%{{opacity:{1 if i == 0 else 0}}}{a}%{{opacity:{1 if i == 0 else 0}}}{z}%,98.5%{{opacity:1}}to{{opacity:{1 if i == 0 else 0}}}}}"
                f".s{i}{{opacity:{1 if i < 4 else 0};animation:s{i} {loop}s linear infinite}}")
        yy = y - 40 if y == y0 else y + 60
        anchor, lx = "middle", x
        if label in ("Ingest", "Postmortem"):
            anchor, lx = "start", 51
        if label == "Diagnose":
            anchor, lx = "end", W - 51
        b += text(label, lx, yy, 31, INK, anchor=anchor)
    # approval gate
    gx = x1 - (straight * .13 - 74) - 34
    b += (f'<rect x="{n(gx-11)}" y="{y1-64}" width="22" height="42" rx="5" fill="{INK}"/><g transform="translate({n(gx)} {y1-52})"><g class="arm">'
          f'<rect x="-7" y="-7" width="14" height="82" rx="7" fill="{CHALK}"/><path d="M-7 13h14v14h-14zM-7 41h14v14h-14z" fill="{RED}"/></g><circle r="9" fill="{CHALK}"/></g>')
    a0, ok = hits["ask"], hits["ok"]
    css += (f"@keyframes arm{{0%,{pct(ok)}%{{transform:none}}{pct(ok+.3)}%,{pct(ok+1.6)}%{{transform:rotate(-96deg)}}{pct(ok+2)}%,to{{transform:none}}}}.arm{{animation:arm {loop}s ease-in-out infinite}}"
            f"@keyframes ask{{0%,{pct(a0)}%{{opacity:0;transform:translateY(8px)}}{pct(a0+.2)}%,{pct(ok-.02)}%{{opacity:1;transform:none}}{pct(ok)}%,to{{opacity:0}}}}.ask{{animation:ask {loop}s linear infinite}}"
            f"@keyframes ok{{0%,{pct(ok-.02)}%{{opacity:0}}{pct(ok)}%,{pct(ok+1.6)}%{{opacity:1}}{pct(ok+1.8)}%,to{{opacity:0}}}}.ok{{opacity:0;animation:ok {loop}s linear infinite}}")
    bx, by, bw = gx - 346, y0 + 47, 304
    for cls, fill, ink, label in (("ask", CHALK, INK, "Roll back? Needs a human"), ("ok", GREEN, CHALK, "Approved by a human")):
        b += (f'<g class="{cls}"><path d="M{n(bx+14)} {by}h{bw-28}a14 14 0 0 1 14 14v7l20 14l-20 6v5a14 14 0 0 1 -14 14h-{bw-28}a14 14 0 0 1 -14 -14v-32a14 14 0 0 1 14 -14z" fill="{fill}"/>'
              + text(label, bx + bw / 2, by + 39, 26, ink, anchor="middle") + "</g>")
    b += (f'<g class="go"><circle r="24" fill="{RED}" stroke="{INK}" stroke-width="5"/><path d="M0 -12V2" stroke="{CHALK}" stroke-width="6" stroke-linecap="round"/><circle cy="11" r="3.6" fill="{CHALK}"/></g>')
    save("incident-agent", W, H, "Incident Agent. An alert rolls through ingest, triage, investigate and diagnose, waits at a gate for a human to approve, then goes through remediate, verify and postmortem.", b, css)


# ---------------------------------------------------------------- firesight

def firesight():
    H = 520
    wall, dark = "#A8182A", "#7E0F20"
    b = f'<rect width="{W}" height="{H}" fill="{wall}"/>'
    b += f'<path d="M560 0H{W}V{H}H470Z" fill="{dark}"/>'
    # smoke
    for i, (x, y, r) in enumerate(((800, 128, 58), (868, 112, 70), (926, 128, 50), (838, 90, 64), (896, 84, 56), (770, 116, 40))):
        b += f'<g transform="translate({x} {y})"><circle class="smoke" style="animation-delay:{-i*.95:.2f}s" r="{r}" fill="#9A3140"/></g>'
    # flame, three layers sharing one base
    base = 470
    b += f'<ellipse cx="810" cy="{base+6}" rx="190" ry="20" fill="#5B0815"/>'
    flames = [
        ("f1", "#F0662B", "M810 0C772 0 668 -22 664 -118C661 -190 712 -214 722 -282C752 -254 758 -226 760 -204C790 -238 806 -292 794 -356C858 -318 884 -252 880 -196C896 -208 906 -226 908 -250C946 -206 960 -160 956 -112C950 -28 858 0 810 0Z"),
        ("f2", YELLOW, "M810 0C776 0 702 -16 700 -88C699 -138 736 -158 744 -204C766 -186 772 -166 774 -148C798 -174 812 -212 806 -258C850 -228 868 -178 864 -138C876 -146 884 -158 886 -176C912 -146 922 -116 918 -82C912 -20 850 0 810 0Z"),
        ("f3", "#FFF3CF", "M810 0C786 0 746 -12 746 -56C746 -92 776 -104 784 -146C818 -124 832 -98 830 -74C838 -80 844 -88 846 -100C862 -82 870 -64 868 -46C864 -12 836 0 810 0Z"),
    ]
    for cls, col, d in flames:
        d = re.sub(r"(-?\d+) (-?\d+)", lambda m: f"{int(m[1]) - 810} {m[2]}", d)
        b += f'<g transform="translate(810 {base})"><path class="{cls}" d="{d}" fill="{col}"/></g>'
    # camera frame
    fx, fy, fw, fh, L = 560, 34, W - 560 - 34, H - 68, 46
    for x, y, a, c in ((fx, fy, 1, 1), (fx + fw, fy, -1, 1), (fx, fy + fh, 1, -1), (fx + fw, fy + fh, -1, -1)):
        b += f'<path d="M{x} {y + c*L}V{y}H{x + a*L}" fill="none" stroke="{CHALK}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    b += f'<circle class="rec" cx="{fx+fw-34}" cy="{fy+34}" r="10" fill="{CHALK}"/>'
    # detections
    def box(cls, x, y, w, h, label, col, ink):
        tw = shape(label, 31)[1] + 28
        return (f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{col}" stroke-width="6"/>'
                f'<rect x="{x-3}" y="{y}" width="{n(tw)}" height="44" fill="{col}"/>' + text(label, x + 11, y + 32, 31, ink) + "</g>")
    b += box("b1", 634, 96, 350, 388, "fire", CHALK, INK)
    b += text("FireSight", 48, 128, 112, CHALK, "tight")
    b += lines(["Watches camera feeds for", "fire and smoke, then sets", "off the alarm."], 51, 186, 33, CHALK)
    b += text("0.82", 48, 420, 96, YELLOW, "tight") + lines(["mAP50 on YOLOv8s,", "40 epochs"], 210, 384, 28, CHALK)
    css = ("@keyframes f1{0%,to{transform:none}25%{transform:scale(1.03,.96) skewX(2deg)}50%{transform:scale(.98,1.04) skewX(-2deg)}75%{transform:scale(1.02,.99) skewX(1.5deg)}}"
           "@keyframes f2{0%,to{transform:none}30%{transform:scale(.96,1.07) skewX(-3deg)}65%{transform:scale(1.04,.93) skewX(3deg)}}"
           "@keyframes f3{0%,to{transform:none}35%{transform:scale(1.05,.9) skewX(4deg)}70%{transform:scale(.94,1.12) skewX(-3deg)}}"
           ".f1{animation:f1 1.5s ease-in-out infinite}.f2{animation:f2 1.05s ease-in-out infinite}.f3{animation:f3 .8s ease-in-out infinite}"
           "@keyframes smoke{0%{transform:translateY(120px) scale(.3)}45%{transform:translate(6px,10px) scale(1)}to{transform:translate(34px,-190px) scale(1.15)}}.smoke{animation:smoke 5.7s linear infinite}"
           "@keyframes rec{0%,49%{opacity:1}50%,to{opacity:.15}}.rec{animation:rec 1.4s linear infinite}"
           "@keyframes b1{0%{opacity:0;transform:translate(-150px,-60px)}8%{opacity:1;transform:translate(-90px,20px)}14%{transform:translate(36px,-14px)}19%{transform:none}23%{opacity:.2}26%{opacity:1}29%{opacity:.2}32%,94%{opacity:1;transform:none}to{opacity:0;transform:none}}"
           ".b1{animation:b1 7s ease-out infinite}")
    save("firesight", W, H, "FireSight. A camera view locks a detection box onto a flame and labels it fire.", b, css)


# ---------------------------------------------------------------- contact plates

ICONS = {
    "portfolio": '<g fill="none" stroke="#141517" stroke-width="6" stroke-linecap="round"><circle r="26"/><ellipse rx="11" ry="26"/><path d="M-26 0H26"/></g>',
    "x": '<path transform="translate(-24 -24) scale(2)" fill="#141517" d="M18.901 1.153h3.68l-8.04 9.19L24 22.846h-7.406l-5.8-7.584-6.638 7.584H.474l8.6-9.83L0 1.154h7.594l5.243 6.932ZM17.61 20.644h2.039L6.486 3.24H4.298Z"/>',
    "instagram": '<g fill="none" stroke="#141517" stroke-width="6.5"><rect x="-25" y="-25" width="50" height="50" rx="15"/><circle r="11"/></g><circle cx="14" cy="-14" r="4" fill="#141517"/>',
    "youtube": '<rect x="-30" y="-21" width="60" height="42" rx="12" fill="#141517"/><path d="M-8 -11L12 0L-8 11Z" fill="#F4F5F2"/>',
    "email": '<rect x="-29" y="-20" width="58" height="40" rx="7" fill="#141517"/><path d="M-22 -12L0 5L22 -12" fill="none" stroke="#F4F5F2" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>',
}


def rim(s, r, size, fill, bottom=False):
    glyphs, w = shape(s, size, "cond", 1.5)
    d = ""
    for (g, gx), nxt in zip(glyphs, [x for _, x in glyphs[1:]] + [w]):
        half = (nxt - gx) / 2
        a = (gx + half - w / 2) / r * (-1 if bottom else 1)
        y = r + size * .7 if bottom else -r
        d += outline(g, size, "cond", -half, y, (0, 0, a))
    return f'<path fill="{fill}" d="{d}"/>'


def contact(name, label, kg, col, ink, edge, delay):
    icon = ICONS.get(name) or text("in", -1, 21, 62, INK, "cond", "middle")
    b = (f'<g transform="translate(110 110)"><g class="spin"><circle r="106" fill="{edge}"/><circle r="102" fill="{col}"/>'
         f'<circle r="99" fill="none" stroke="#fff" stroke-opacity=".25" stroke-width="2.5"/>' + rim(label, 74, 27, ink) + rim(kg, 70, 22, ink, True)
         + f'<circle r="58" fill="#000" opacity=".22"/></g><circle r="54" fill="url(#hub)"/><circle r="47" fill="#F4F5F2"/>{icon}</g>')
    css = ("@keyframes spin{0%,72%{transform:none}96%,to{transform:rotate(360deg)}}"
           f".spin{{animation:spin 9s cubic-bezier(.3,0,.15,1) {delay}s infinite}}")
    defs = '<linearGradient id="hub" x2="1" y2="1"><stop stop-color="#E8EAED"/><stop offset="1" stop-color="#7E848C"/></linearGradient>'
    save(f"plate-{name}", 220, 220, f"{label}", b, css, defs)


if __name__ == "__main__":
    for t in THEMES:
        hero(t)
        piles(t)
    pager()
    verdict("good-lift", "#FBFAF3", "#FFFFFF", "Good lift", "Three white lights.")
    verdict("no-lift", "#F0333B", "#FF3B43", "No lift", "Three reds. Rack it, try again.")
    agent()
    firesight()
    for i, row in enumerate((
        ("linkedin", "LinkedIn", "20 kg", BLUE, CHALK, "#123F92"),
        ("portfolio", "Portfolio", "5 kg", CHALK, INK, "#A9ADB3"),
        ("email", "Email", "10 kg", GREEN, CHALK, "#12703E"),
        ("x", "Twitter", "2.5 kg", "#26282C", CHALK, "#5A5E65"),
        ("youtube", "YouTube", "25 kg", RED, CHALK, "#9E1820"),
        ("instagram", "Instagram", "15 kg", YELLOW, INK, "#B98900"),
    )):
        contact(*row, delay=i * .5)
