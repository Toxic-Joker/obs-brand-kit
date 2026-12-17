"""The brand's motion assets, built as EffectCraft comps and rendered to WebM / PNG.

Every builder takes (brand, work) and returns {"file", "w", "h"}; `work.proj(name)` is where its
editable .ecproj goes, `work.out(file)` where the rendered file goes.
Style rules: one accent, thin strokes, eased 0.3-0.6 s moves, slow loops. Nothing flashes.
"""
import os, re
from .ec import Comp, Sfx, svg, LIB, encode_webm
from .brand import layout_refs

W, H = 1920, 1080
LOGOS = os.path.join(os.path.dirname(__file__), "logos")

# ---------------------------------------------------------------- helpers
def period(b):
    return 12.0 if b["style"]["motion"] == "calm" else 8.0

def glyph(platform, size, fill):
    d = re.search(r'<path d="([^"]+)"', open(os.path.join(LOGOS, f"{platform}.svg"), encoding="utf-8").read()).group(1)
    return svg(size, size, f'<g transform="scale({size / 24:.4f})"><path d="{d}" fill="{fill}"/></g>')

def rrect(w, h, r, fill, fill_op=1.0, stroke=None, sw=0, stroke_op=1.0):
    s = f' stroke="{stroke}" stroke-width="{sw}" stroke-opacity="{stroke_op}"' if stroke else ""
    o = sw / 2
    return svg(w, h, f'<rect x="{o}" y="{o}" width="{w - sw}" height="{h - sw}" rx="{max(0, r - o)}" '
                     f'fill="{fill}" fill-opacity="{fill_op}"{s}/>')

def cut_rect(w, h, c, fill, fill_op=1.0, stroke=None, sw=0, stroke_op=1.0):
    """Rectangle with the top-left and bottom-right corners cut off (style.frame: angular)."""
    o = sw / 2; c = max(c, o)
    pts = f"{o + c},{o} {w - o},{o} {w - o},{h - o - c} {w - o - c},{h - o} {o},{h - o} {o},{o + c}"
    st = f' stroke="{stroke}" stroke-width="{sw}" stroke-opacity="{stroke_op}" stroke-linejoin="miter"' if stroke else ""
    return svg(w, h, f'<polygon points="{pts}" fill="{fill}" fill-opacity="{fill_op}"{st}/>')

def box(b, w, h, r, fill, fill_op=1.0, stroke=None, sw=0, stroke_op=1.0):
    """The brand's panel shape: rounded, or cut corners with a primary edge when style.frame is angular."""
    if b["style"]["frame"] == "angular":
        return cut_rect(w, h, min(max(r, 12), h * 0.4), fill, fill_op, b.palette["primary"], max(sw, 2), 0.9)
    return rrect(w, h, r, fill, fill_op, stroke, sw, stroke_op)

def slant(w, h, fill, op=1.0, skew=0.45):
    """Parallelogram leaning right, w wide at any height (the svg is w + h*skew wide)."""
    k = h * skew
    return svg(round(w + k), round(h), f'<polygon points="{k:.1f},0 {w + k:.1f},0 {w:.1f},{h} 0,{h}" fill="{fill}" fill-opacity="{op}"/>')

def slashes(c, name, n, x, y, w, h, fill, P, gap=None):
    """A row of n small slants ("////") that light up one after another on a P-second loop."""
    gap = gap or w * 1.35
    for i in range(n):
        c.shape(f"{name} {i}", slant(w, h, fill), [0, h / 2], [x + i * gap, y], {
            "transform/opacity": LIB + f"45+55*Math.max(0,Math.sin(2*Math.PI*time/{P / 2}-{i * 0.7:.2f}))"})

PLATFORM_NAMES = {"twitch": "Twitch", "youtube": "YouTube", "x": "X", "instagram": "Instagram",
                  "tiktok": "TikTok", "snapchat": "Snapchat"}

def logo_size(path):
    s = open(path, encoding="utf-8").read()
    m = re.search(r'viewBox="\s*[-\d.]+\s+[-\d.]+\s+([\d.]+)\s+([\d.]+)', s)
    return (float(m.group(1)), float(m.group(2))) if m else (200.0, 200.0)

def add_logo(c, b, pos, size, k="1", exprs=None):
    """Brand logo centred on pos, `size` px wide. k: JS expression for a 0..1 scale factor."""
    p = b["logo_path"]
    e = dict(exprs or {})
    if not p:  # no logo: a monogram tile
        p_svg = svg(200, 200, f'<rect x="4" y="4" width="192" height="192" rx="40" fill="{b.palette["surface"]}" '
                              f'stroke="{b.palette["primary"]}" stroke-width="6"/>')
        c.shape("Logo tile", p_svg, [100, 100], pos, {**e, "transform/scale": LIB + f"var k={k};[k*{size/2},k*{size/2},100]"})
        return c.text("Logo letter", b.name[0].upper(), [pos[0], pos[1] + size * 0.17], size * 0.48,
                      b.fonts["heading"], b.palette["text"])
    if p.lower().endswith(".svg"):
        lw, lh = logo_size(p)
        sc = size / lw * 100
        e["transform/scale"] = LIB + f"var k={k};[k*{sc},k*{sc},100]"
        return c.shape("Logo", open(p, encoding="utf-8").read(), [lw / 2, lh / 2], pos, e)
    return c.image("Logo", p, pos, size, {**e, "transform/scale": f"var k={k}"})

def mix(a, b_, t):
    """Blend two hex colours (t=0 -> a, t=1 -> b_)."""
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; cb = [int(b_[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ca, cb))

def text_outline(b, size):
    """Bubble style gives free-standing text an outline so it reads on light backgrounds."""
    return {"outline": b.palette["outline"], "outline_w": max(3, size * 0.12)} if b["style"]["title"] == "bubble" else {}

def cloud_svg(w, h, fill, shade, seed, flat_bottom=True):
    """A puffy cloud: a row of overlapping circles on a rounded base, shaded towards the bottom."""
    import random
    rnd = random.Random(seed)
    body = (f'<defs><linearGradient id="c{seed}" x1="0" y1="0" x2="0" y2="1"><stop offset="0.35" stop-color="{fill}"/>'
            f'<stop offset="1" stop-color="{shade}"/></linearGradient></defs><g fill="url(#c{seed})">')
    x, base = 0.0, h * 0.62
    while x < w:
        r = rnd.uniform(0.22, 0.38) * h
        cx = min(max(x + r * 0.7, r), w - r)
        body += f'<circle cx="{cx:.1f}" cy="{base - rnd.uniform(0, 0.25) * h + r * 0.35:.1f}" r="{r:.1f}"/>'
        x += r * 1.15
    body += f'<rect x="0" y="{base:.1f}" width="{w}" height="{h - base:.1f}" rx="{(h - base) / 2 if not flat_bottom else 0:.1f}"/></g>'
    return svg(w, h, body)

def sparkle_svg(d, col):
    m = d / 2; k = d * 0.11
    return svg(d, d, f'<path d="M{m} 0 Q{m + k} {m - k} {d} {m} Q{m + k} {m + k} {m} {d} Q{m - k} {m + k} 0 {m} Q{m - k} {m - k} {m} 0Z" fill="{col}"/>')

def add_sky(c, b, P, cw=W, ch=H):
    """Pastel sky: diagonal gradient, clouds along the bottom and top corners, twinkling sparkles."""
    import random
    p = b.palette; rnd = random.Random(7)
    grad = (f'<defs><linearGradient id="sky" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{p["bg"]}"/>'
            f'<stop offset="0.55" stop-color="{mix(p["bg"], p["bg2"], 0.55)}"/><stop offset="1" stop-color="{p["bg2"]}"/>'
            f'</linearGradient></defs><rect width="{cw}" height="{ch}" fill="url(#sky)"/>')
    c.shape("Sky", svg(cw, ch, grad), [0, 0], [0, 0])
    sx, sy = cw / W, ch / H
    for layer in range(2):  # star dust, two layers fading in turn
        dots = "".join(f'<circle cx="{rnd.uniform(0, cw):.0f}" cy="{rnd.uniform(0, ch * 0.8):.0f}" r="{rnd.uniform(1.5, 4):.1f}" '
                       f'fill="{p["sparkle"]}" fill-opacity="{rnd.uniform(0.4, 0.9):.2f}"/>' for _ in range(45))
        c.shape(f"Dust {layer}", svg(cw, ch, dots), [0, 0], [0, 0], {
            "transform/opacity": LIB + f"55+40*Math.sin(2*Math.PI*time/{P / 2}+{layer * 3.1416})"})
    for i in range(11):
        d = rnd.uniform(26, 60); x, y = rnd.uniform(60, cw - 60), rnd.uniform(40, ch * 0.75)
        n = rnd.choice((2, 3, 4)); ph = rnd.uniform(0, 6.28)
        c.shape(f"Sparkle {i}", sparkle_svg(d, p["sparkle"]), [d / 2, d / 2], [x, y], {
            "transform/scale": LIB + f"var k=0.55+0.45*Math.abs(Math.sin(Math.PI*time*{n}/{P}+{ph:.2f}));[k*100,k*100,100]",
            "transform/opacity": LIB + f"40+60*Math.abs(Math.sin(Math.PI*time*{n}/{P}+{ph:.2f}))"})
    shade = mix(p["cloud"], p["bg2"], 0.28)
    clouds = [  # (x centre, y centre, w, h, flip)
        (180, 1000, 760, 380, False), (760, 1060, 900, 360, False), (1300, 1040, 820, 380, False),
        (1820, 980, 760, 420, False), (60, 60, 620, 360, True), (1880, 70, 640, 380, True)]
    k = min(1.0, sx * 1.4)  # narrower canvas: smaller clouds
    for i, (x, y, w, h, flip) in enumerate(clouds):
        x, w, h = x * sx, int(w * k), int(h * k)
        if not flip:  # keep bottom clouds hugging the bottom edge
            y = ch - (H - y) * k
        flipy = -100 if flip else 100
        c.shape(f"Cloud {i}", cloud_svg(w, h, p["cloud"], shade, 20 + i), [w / 2, h / 2], [x, y], {
            "transform/position": LIB + f"[{x}+16*loop(time,{P})*{1 if i % 2 else -1},{y}+5*Math.cos(2*Math.PI*time/{P}),0]",
            "transform/scale": f"[100,{flipy},100]"})

def add_pitch(c, b, P, cw=W, ch=H):
    """Match-night background: dark radial gradient, drifting floodlight streaks, faint triangle grids
    on the sides and angled slashes in the corners."""
    import random, math
    p = b.palette; rnd = random.Random(5); sx = cw / W
    base = (f'<defs><radialGradient id="pb" cx="0.58" cy="0.32" r="0.85"><stop offset="0" stop-color="{p["bg2"]}"/>'
            f'<stop offset="1" stop-color="{p["bg"]}"/></radialGradient></defs><rect width="{cw}" height="{ch}" fill="url(#pb)"/>')
    c.shape("Pitch", svg(cw, ch, base), [0, 0], [0, 0])
    for i in range(6):  # floodlight streaks, rising to the right like stadium light trails
        L = rnd.uniform(520, 980) * max(sx, 0.7); t = rnd.uniform(4, 10); a = math.radians(rnd.uniform(9, 16))
        sw_, sh_ = L * math.cos(a), L * math.sin(a) + t
        x, y = rnd.uniform(0.2, 0.9) * cw, rnd.uniform(0.08, 0.55) * ch
        st = (f'<defs><linearGradient id="s{i}" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="{p["primary"]}" stop-opacity="0"/>'
              f'<stop offset="0.6" stop-color="{p["accent"]}" stop-opacity="0.55"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>'
              f'</linearGradient></defs><polygon points="0,{sh_:.0f} {sw_:.0f},{t:.0f} {sw_:.0f},0 0,{sh_ - t:.0f}" fill="url(#s{i})"/>')
        ph = rnd.uniform(0, 6.28); dx = rnd.uniform(60, 140)
        c.shape(f"Streak {i}", svg(round(sw_), round(sh_), st), [sw_ / 2, sh_ / 2], [x, y], {
            "transform/position": LIB + f"[{x:.0f}+{dx:.0f}*Math.sin(2*Math.PI*time/{P}+{ph:.2f}),{y:.0f}-{dx * 0.22:.0f}*Math.sin(2*Math.PI*time/{P}+{ph:.2f}),0]",
            "transform/opacity": LIB + f"35+30*Math.sin(2*Math.PI*time/{P / 2}+{ph:.2f})"})
    def tri_grid(wd, hd, fade_right):  # small down-pointing triangle outlines, fading towards the centre
        body = ""; step_x, step_y, d = 46, 42, 16
        for gy in range(0, int(hd), step_y):
            for gx in range(0, int(wd), step_x):
                f_ = gx / wd if fade_right else 1 - gx / wd
                op = 0.42 * (1 - f_) ** 1.5
                if op < 0.03:
                    continue
                body += (f'<polygon points="{gx},{gy} {gx + d},{gy} {gx + d / 2},{gy + d * 0.9:.1f}" fill="none" '
                         f'stroke="{p["primary"]}" stroke-width="2" stroke-opacity="{op:.2f}"/>')
        return svg(int(wd), int(hd), body)
    gw, gh = 400 * min(1, sx * 1.3), ch * 0.72
    for name, x, fade_right, ph in (("Grid left", 18, True, 0), ("Grid right", cw - gw * 0.7, False, 3.14)):
        c.shape(name, tri_grid(gw * (1 if fade_right else 0.7), gh, fade_right), [0, 0], [x, ch * 0.12], {
            "transform/opacity": LIB + f"75+25*Math.sin(2*Math.PI*time/{P}+{ph})"})
    k = min(1.0, sx * 1.4)
    corners = [  # (x, y, w, h, opacity) of the corner slashes
        (-90, -30, 150, 330, 1), (130, -20, 70, 150, 0.9), (-70, ch - 190 * k, 110, 260, 0.85),
        (cw - 150 * k, ch - 230 * k, 190, 300, 1), (cw - 60 * k, 40, 50, 210, 0.55)]
    for i, (x, y, w, h, op) in enumerate(corners):
        w, h = w * k, h * k
        sg = 1 if i % 2 else -1
        c.shape(f"Corner slash {i}", slant(w, h, p["primary"], op), [0, 0], [x, y], {
            "transform/position": LIB + f"[{x:.0f}+10*loop(time,{P})*{sg},{y:.0f}-22*loop(time,{P})*{sg},0]"})
    if cw > ch:  # three short stripes bottom right, like a kit badge
        for i in range(3):
            c.shape(f"Stripe {i}", slant(38, 60, p["primary"], 0.95), [0, 0], [cw - 470 + i * 62, ch - 96])

def add_halftone(c, b, P, cw=W, ch=H):
    """Comic-book background: dark radial gradient, halftone dot patches in two opposite corners
    (dots shrink away from the corner), drifting slowly."""
    import math
    p = b.palette
    base = (f'<defs><radialGradient id="hb" cx="0.5" cy="0.45" r="0.8"><stop offset="0" stop-color="{p["bg2"]}"/>'
            f'<stop offset="1" stop-color="{p["bg"]}"/></radialGradient></defs><rect width="{cw}" height="{ch}" fill="url(#hb)"/>')
    c.shape("Paper", svg(cw, ch, base), [0, 0], [0, 0])
    def dots(wd, hd, fx, fy):
        """The patch as several SVGs of a few rows each (one big SVG overflows the CLI's command line)."""
        step, chunks, body = 28, [], ""
        far = min(wd, hd) * 0.92  # dots die out before the patch edge: a round falloff, no visible box
        for gy in range(step // 2, int(hd), step):
            for gx in range(step // 2, int(wd), step):
                r = step * 0.42 * (1 - math.hypot(gx - fx * wd, gy - fy * hd) / far)
                if r > 1.2:
                    body += f'<circle cx="{gx}" cy="{gy}" r="{r:.1f}"/>'
            if len(body) > 9000:
                chunks.append(body); body = ""
        chunks.append(body)
        return [svg(int(wd), int(hd), f'<g fill="{p["primary"]}" fill-opacity="0.30">{b_}</g>') for b_ in chunks if b_]
    m = 24; wd = hd = max(cw, ch) * 0.5 + 2 * m
    for name, x, y, fx, fy, sg in (("Dots top-left", -m, -m, 0, 0, 1), ("Dots bottom-right", cw - wd + m, ch - hd + m, 1, 1, -1)):
        for i, part in enumerate(dots(wd, hd, fx, fy)):
            c.shape(f"{name} {i}", part, [0, 0], [x, y], {
                "transform/position": LIB + f"[{x:.0f}+{sg}*14*loop(time,{P}),{y:.0f}+{sg}*8*Math.cos(2*Math.PI*time/{P}),0]"})

def chequer_svg(d, n, dark, light):
    """n x n chequered-flag square, d px wide."""
    s = d / n
    cells = "".join(f'<rect x="{i * s:.2f}" y="{j * s:.2f}" width="{s:.2f}" height="{s:.2f}"/>'
                    for j in range(n) for i in range(n) if (i + j) % 2 == 0)
    return svg(d, d, f'<rect width="{d}" height="{d}" fill="{light}"/><g fill="{dark}">{cells}</g>')

def add_track(c, b, P, cw=W, ch=H):
    """Race-broadcast background: flat dark gradient (palette.bg -> palette.bg2), thin diagonal light lines
    (white, every third in palette.primary) gliding along their own direction and fading in and out on the
    loop, slanted primary bands in two corners and a small chequered-flag square."""
    import random, math
    p = b.palette; rnd = random.Random(9); sx = cw / W
    base = (f'<defs><linearGradient id="tb" x1="0" y1="0" x2="0.35" y2="1"><stop offset="0" stop-color="{p["bg"]}"/>'
            f'<stop offset="1" stop-color="{p["bg2"]}"/></linearGradient></defs><rect width="{cw}" height="{ch}" fill="url(#tb)"/>')
    c.shape("Track", svg(cw, ch, base), [0, 0], [0, 0])
    a = math.radians(30); ca, sa = math.cos(a), math.sin(a)
    for i in range(8):
        col = p["primary"] if i % 3 == 1 else p["text"]
        L = rnd.uniform(520, 1000) * max(sx, 0.75); t = 2
        lw, lh = L * ca, L * sa + t
        ln = (f'<defs><linearGradient id="l{i}" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="{col}" stop-opacity="0"/>'
              f'<stop offset="0.5" stop-color="{col}" stop-opacity="0.85"/><stop offset="1" stop-color="{col}" stop-opacity="0"/>'
              f'</linearGradient></defs><polygon points="0,{lh:.1f} {lw:.1f},{t} {lw:.1f},0 0,{lh - t:.1f}" fill="url(#l{i})"/>')
        x, y = rnd.uniform(0.05, 0.95) * cw, rnd.uniform(0.1, 0.9) * ch
        ph = i / 8 + rnd.uniform(0, 0.06); d = rnd.uniform(360, 620) * max(sx, 0.75)
        op = 0.35 * (0.8 if col == p["primary"] else 1)
        f_ = f"((time/{P}+{ph:.3f})%1)"
        c.shape(f"Light line {i}", svg(round(lw), round(lh), ln), [lw / 2, lh / 2], [x, y], {
            "transform/position": LIB + f"var u=({f_}-0.5)*{d:.0f};[{x:.0f}+u*{ca:.4f},{y:.0f}-u*{sa:.4f},0]",
            "transform/opacity": LIB + f"{op * 100:.0f}*Math.sin(Math.PI*{f_})"})
    k = min(1.0, sx * 1.4)
    for i, (x, y, w, h, op) in enumerate([(-60, ch - 230 * k, 120, 300, 1), (90, ch - 150 * k, 46, 200, 0.85),
                                          (cw - 120 * k, -40, 110, 260, 0.9), (cw - 210 * k, -30, 40, 150, 0.7)]):
        w, h = w * k, h * k; sg = 1 if i < 2 else -1
        c.shape(f"Corner band {i}", slant(w, h, p["primary"], op), [0, 0], [x, y], {
            "transform/position": LIB + f"[{x:.0f}+8*Math.sin(2*Math.PI*time/{P})*{sg},{y:.0f}-14*Math.sin(2*Math.PI*time/{P})*{sg},0]"})
    d = 44
    c.shape("Chequer", chequer_svg(d, 4, p["bg2"], p["text"]), [d / 2, d / 2], [cw - 60 * k - d / 2, ch - 60 * k - d / 2])

def comic_text(c, b, name, text, pos, size, exprs=None, fill="#FFFFFF"):
    """Comic lettering: heading font with a dark outline and a hard offset shadow in the primary colour."""
    p = b.palette; f = b.fonts; d = max(3, size * 0.055)
    c.text(f"{name} shadow", text, [pos[0] + d, pos[1] + d], size, f["heading"], p["primary"], style=f["heading_style"],
           outline=p["outline"], outline_w=max(2, size * 0.05), exprs=exprs)
    return c.text(name, text, pos, size, f["heading"], fill, style=f["heading_style"],
                  outline=p["outline"], outline_w=max(2, size * 0.05), exprs=exprs)

def add_bg(c, b, P, cw=W, ch=H):
    """Brand background on a seamless loop of P seconds: 'glow' (flat with two soft glows), 'sky', 'pitch'
    or 'halftone'."""
    if b["style"]["background"] == "halftone":
        return add_halftone(c, b, P, cw, ch)
    if b["style"]["background"] == "sky":
        return add_sky(c, b, P, cw, ch)
    if b["style"]["background"] == "pitch":
        return add_pitch(c, b, P, cw, ch)
    if b["style"]["background"] == "track":
        return add_track(c, b, P, cw, ch)
    p = b.palette; sx, sy = cw / W, ch / H
    c.shape("Background", svg(cw, ch, f'<rect width="{cw}" height="{ch}" fill="{p["bg"]}"/>'), [0, 0], [0, 0])
    def glow(name, col, op, r):
        g = (f'<defs><radialGradient id="g"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/>'
             f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient></defs>'
             f'<circle cx="{r}" cy="{r}" r="{r}" fill="url(#g)"/>')
        return svg(2 * r, 2 * r, g)
    c.shape("Glow 1", glow("g1", p["primary"], 0.20, 760), [760, 760], [520 * sx, 360 * sy], {
        "transform/position": LIB + f"[{520 * sx}+160*loop(time,{P}),{360 * sy}+90*Math.cos(2*Math.PI*time/{P}),0]"})
    c.shape("Glow 2", glow("g2", p["accent"], 0.07, 620), [620, 620], [1460 * sx, 820 * sy], {
        "transform/position": LIB + f"[{1460 * sx}-140*loop(time,{P}),{820 * sy}-70*Math.cos(2*Math.PI*time/{P}),0]"})

def measure(b, work, items):
    """items: [(text, font, size, style)] -> widths in px."""
    c = Comp("Measure", 2000, 200, 1, work.proj("_measure"))
    names = []
    for i, (t, font, size, style) in enumerate(items):
        n = f"m{i}"
        c.text(n, t, [100, 100], size, font, "#ffffff", style=style, justify="left")
        names.append(n)
    w = c.text_widths(names)
    return [w[n] for n in names]

def video(c, work, file, alpha, audio=None):
    tmp = c.render_video(work.out(file), alpha)
    wav = None
    if audio:
        wav = work.out(file + ".wav"); audio.write(wav)
    encode_webm(tmp, work.out(file), alpha, wav)
    if wav:
        os.remove(wav)
    return {"file": file, "w": c.w, "h": c.h}

def still(c, work, file):
    c.still(0, work.out(file), transparent=True)
    return {"file": file, "w": c.w, "h": c.h}

# ---------------------------------------------------------------- full-screen scenes
def bubble_title(c, b, work, kind, P, cw=W, ch=H):
    """Bubbly outlined title: optional kicker line, heading split over two lines, gentle breathing."""
    p = b.palette; f = b.fonts; font, st = f["heading"], f["heading_style"]
    head = b.text[kind].upper()
    words = head.split(" ")
    lines = [" ".join(words[:-1]), words[-1]] if len(words) > 1 and len(head) > 9 else [head]
    kicker = (b.text.get(f"{kind}_kicker") or "").upper()
    size = 210 if len(lines) == 2 else 190
    widths = measure(b, work, [(l, font, size, st) for l in lines] + ([(kicker, font, 92, st)] if kicker else []))
    size = size * min(1.0, cw * 0.78 / max(widths[:len(lines)]))
    ks = 92 * min(1.0, cw * 0.73 / widths[-1]) if kicker else 0
    cx = cw / 2
    top = (300 if kicker else 380) if ch <= cw else ch * 0.3
    if b["style"]["screen_logo"] and b["logo_path"]:
        add_logo(c, b, [cx, top - (130 if kicker else 70)], 120)
    if kicker:
        c.text("Kicker", kicker, [cx, top], ks, font, p["accent"], style=st, outline=p["outline"], outline_w=ks * 0.14,
               exprs={"transform/scale": LIB + f"var k=1+0.012*loop(time,{P / 2});[k*100,k*100,100]"})
    y = top + size * 0.95
    for i, line in enumerate(lines):
        e = {"transform/scale": LIB + f"var k=1+0.015*Math.sin(2*Math.PI*time/{P / 2}+{0.9 * (i + 1)});[k*100,k*100,100]"}
        c.text(f"Line {i} depth", line, [cx, y + size * 0.05], size, font, p["outline"], style=st,
               outline=p["outline"], outline_w=size * 0.12, exprs=e)
        c.text(f"Line {i}", line, [cx, y], size, font, "#FFFFFF", style=st, outline=p["outline"],
               outline_w=size * 0.1, exprs=e)
        y += size * 1.08
    sub = b.text.get(f"{kind}_sub")
    if sub:
        c.text("Sub", sub, [cx, y - size * 0.35], 44, f["body"], "#FFFFFF", **text_outline(b, 44))

def sport_title(c, b, work, kind, P, cw=W, ch=H):
    """Heavy italic two-tone title: first words in the text colour, last word in the primary colour,
    a slashed rule underneath. Sits on the left when chat shows on the screens, centred otherwise."""
    p = b.palette; f = b.fonts; font, st = f["heading"], f["heading_style"]
    head = b.text[kind].upper(); words = head.split(" ")
    lines = [" ".join(words[:-1]), words[-1]] if len(words) > 1 else [head]
    kicker = (b.text.get(f"{kind}_kicker") or "").upper()
    horiz = cw > ch
    side = horiz and b["layout"]["chat_on_screens"]
    cx = SPORT_TITLE_X if side else cw / 2
    room = 1140 if side else cw * 0.86
    size = 210 if horiz else 170
    widths = measure(b, work, [(l, font, size, st) for l in lines] + ([(kicker, font, 60, st)] if kicker else []))
    size = size * min(1.0, room / max(widths[:len(lines)]))
    ks = 60 * min(1.0, room / widths[-1]) if kicker else 0
    avatar = side and b["avatar_path"] and kind in b["avatar_screens"]
    if avatar:  # avatar top-left, title lower so it overlaps the faded bottom of the avatar
        size = min(size, 175)
    lh = size * 0.92
    y1 = (ch * 0.5 if len(lines) == 2 else ch * 0.58) if horiz else ch * 0.36
    if avatar:
        y1 = AVATAR_TITLE_Y
        add_avatar(c, b, P, cx)
    top = y1 - size * 0.78
    if kicker:
        c.text("Kicker", kicker, [cx, top - ks * 0.3], ks, font, p["accent"], style=st)
        top -= ks * 1.2
    if b["style"]["screen_logo"] and b["logo_path"]:
        add_logo(c, b, [cx, top - 90], 130, exprs={"transform/position": LIB + f"[{cx},{top - 90}+5*loop(time,{P / 2}),0]"})
    for i, line in enumerate(lines):
        y = y1 + i * lh
        col = p["primary"] if (i == len(lines) - 1 and len(lines) > 1) else p["text"]
        e = {"transform/scale": LIB + f"var k=1+0.008*Math.sin(2*Math.PI*time/{P / 2}+{0.8 * i});[k*100,k*100,100]"}
        c.text(f"Line {i} shadow", line, [cx + size * 0.035, y + size * 0.045], size, font, "#000000", style=st,
               exprs={**e, "transform/opacity": "55"})
        c.text(f"Line {i}", line, [cx, y], size, font, col, style=st, exprs=e)
    ry = y1 + (len(lines) - 1) * lh + size * 0.26
    half = room / 2
    for name, x0, x1 in (("Rule left", cx - half, cx - 110), ("Rule right", cx + 110, cx + half)):
        w = x1 - x0; fade_in = name.endswith("left")
        g = (f'<defs><linearGradient id="r"><stop offset="0" stop-color="{p["primary"]}" stop-opacity="{0 if fade_in else 1}"/>'
             f'<stop offset="1" stop-color="{p["primary"]}" stop-opacity="{1 if fade_in else 0}"/></linearGradient></defs>'
             f'<rect width="{w:.0f}" height="4" fill="url(#r)"/>')
        c.shape(name, svg(round(w), 4, g), [0, 2], [x0, ry])
    slashes(c, "Slash", 4, cx - 88, ry, 26, 30, p["primary"], P, gap=46)
    sub = b.text.get(f"{kind}_sub")
    if sub:
        c.text("Sub", sub, [cx, ry + 70], 42, f["body"], p["muted"], style="Medium")

def add_avatar(c, b, P, cx):
    """The brand's avatar PNG, 560 px wide, top of the left half, fading out towards the title, with
    a soft glow behind it and a slow float."""
    import struct
    p = b.palette
    with open(b["avatar_path"], "rb") as fh:
        nw, nh = struct.unpack(">II", fh.read(24)[16:24])
    w = 560; h = nh * w / nw; top = 24; x = cx - 230; y = top + h / 2
    r = 420
    g = (f'<defs><radialGradient id="ag"><stop offset="0" stop-color="{p["primary"]}" stop-opacity="0.35"/>'
         f'<stop offset="1" stop-color="{p["primary"]}" stop-opacity="0"/></radialGradient></defs>'
         f'<circle cx="{r}" cy="{r}" r="{r}" fill="url(#ag)"/>')
    c.shape("Avatar glow", svg(2 * r, 2 * r, g), [r, r], [x, top + 300], {
        "transform/opacity": LIB + f"80+20*loop(time,{P})"})
    layer = c.image("Avatar", b["avatar_path"], [x, y], w, {
        "transform/position": LIB + f"[{x},{y:.0f}+5*loop(time,{P / 2}),0]"})
    fade_end = AVATAR_TITLE_Y + 20
    mh = fade_end - top + 40  # matte: solid down to the head and chest, fading out above the title
    m = (f'<defs><linearGradient id="am" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/>'
         f'<stop offset="{(AVATAR_TITLE_Y - 200 - top) / mh:.3f}" stop-color="#fff"/><stop offset="{(fade_end - top) / mh:.3f}" '
         f'stop-color="#fff" stop-opacity="0"/></linearGradient></defs><rect width="{w + 80}" height="{mh:.0f}" fill="url(#am)"/>')
    matte = c.shape("Avatar matte", svg(w + 80, round(mh), m), [0, 0], [x - w / 2 - 40, top - 40])
    c.run(("layer.setTrackMatte", {"layer": layer, "matte": matte, "kind": "alpha"}))

def comic_title(c, b, work, kind, P, cw=W, ch=H):
    """A tilted comic panel with the logo inside (white ink border, offset shadow), lettered title under it."""
    p = b.palette; f = b.fonts; horiz = cw > ch
    s = 400 if horiz else 520
    cx, py = cw / 2, ch * (0.36 if horiz else 0.24)  # portrait: clear of the topic line over the socials column
    def float_(dx=0, dy=0):
        return {"transform/position": LIB + f"[{cx + dx},{py + dy}+6*loop(time,{P / 2}),0]"}
    def quad(col, extra=""):
        return svg(s + 8, s + 8, f'<polygon points="4,{4 + s * 0.04:.0f} {s + 4},4 {s * 0.985 + 4:.0f},{s + 4} '
                                 f'{s * 0.015 + 4:.0f},{s * 0.96 + 4:.0f}" fill="{col}"{extra}/>')
    c.shape("Panel shadow", quad(p["primary"]), [s / 2 + 4, s / 2 + 4], [cx + 16, py + 16], float_(16, 16))
    c.shape("Panel", quad(p["bg2"], ' stroke="#FFFFFF" stroke-width="8" stroke-linejoin="miter"'), [s / 2 + 4, s / 2 + 4],
            [cx, py], float_())
    add_logo(c, b, [cx, py], s * 0.8, k=f"1+0.02*loop(time,{P})", exprs=float_())
    head = b.text[kind].upper(); words = head.split(" ")
    lines = [head] if horiz or len(words) < 2 or len(head) <= 9 else [" ".join(words[:-1]), words[-1]]
    size = 120 if horiz else 150
    widths = measure(b, work, [(l, f["heading"], size, f["heading_style"]) for l in lines])
    size *= min(1.0, cw * 0.84 / max(widths))
    y = py + s / 2 + 40 + size * 0.9
    for i, line in enumerate(lines):
        comic_text(c, b, f"Line {i}", line, [cx, y], size, exprs={
            "transform/scale": LIB + f"var k=1+0.01*Math.sin(2*Math.PI*time/{P / 2}+{0.9 * i});[k*100,k*100,100]"})
        y += size * 1.0
    sub = b.text.get(f"{kind}_sub")
    if sub:
        c.text("Sub", sub, [cx, y - size * 0.25], 40 if horiz else 46, f["body"], p["muted"], style="Medium")

AVATAR_TITLE_Y = 650  # first title line baseline when the avatar shows

SPORT_TITLE_X = 650  # centre of the sport title when chat sits on the right (layout.py lines things up on it)

def screen(kind, cw=W, ch=H, suffix=""):
    def build(b, work):
        P = period(b); p = b.palette; f = b.fonts
        name = f"screen_{kind}{suffix}"
        c = Comp(f"Screen {kind}{suffix}", cw, ch, P, work.proj(name))
        add_bg(c, b, P, cw, ch)
        titles = {"bubble": bubble_title, "sport": sport_title, "comic": comic_title}
        if b["style"]["title"] in titles:
            titles[b["style"]["title"]](c, b, work, kind, P, cw, ch)
            return video(c, work, f"{name}.webm", alpha=False)
        cx, fy = cw / 2, (lambda y: y / H * ch)  # clean layout: same proportions on any canvas
        if b["style"]["screen_logo"]:
            add_logo(c, b, [cx, fy(370)], 190, exprs={
                "transform/position": LIB + f"[{cx},{fy(370)}+6*loop(time,{P / 2}),0]"})
        hs = 92 * min(1.0, cw / W * 1.6)
        c.text("Heading", b.text[kind], [cx, fy(590)], hs, f["heading"], p["text"], style=f["heading_style"])
        if b.text.get(f"{kind}_sub"):
            c.text("Sub", b.text[f"{kind}_sub"], [cx, fy(590) + 60], 34, f["body"], p["muted"], style="Regular")
        by = fy(590) + 130
        if kind in ("starting", "brb"):  # a quiet "something is happening" bar
            c.shape("Track", rrect(320, 4, 2, p["text"], 0.12), [160, 2], [cx, by])
            c.shape("Runner", rrect(64, 4, 2, p["primary"]), [32, 2], [cx, by], {
                "transform/position": LIB + f"[{cx}+128*loop(time,{P / 4}),{by},0]"})
        else:
            c.shape("Rule", rrect(48, 4, 2, p["accent"]), [24, 2], [cx, by])
        return video(c, work, f"{name}.webm", alpha=False)
    return build

def bg_loop(cw=W, ch=H, suffix=""):
    def build(b, work):
        P = period(b)
        c = Comp(f"Background loop{suffix}", cw, ch, P, work.proj(f"bg_loop{suffix}"))
        add_bg(c, b, P, cw, ch)
        return video(c, work, f"bg_loop{suffix}.webm", alpha=False)
    return build

# ---------------------------------------------------------------- transition
STINGER_POINT_MS = 600

def stinger(cw=W, ch=H, suffix=""):
    """Brand stinger: 'panels' wipe, 'clouds' roll-in, or the brand's own file (copied as is)."""
    def build(b, work):
        t = b["transition"]
        if t.get("file"):
            import shutil
            src = os.path.join(b.dir, t["file"] if not suffix else t.get("file_vertical", t["file"]))
            name = f"stinger{suffix}" + os.path.splitext(src)[1].lower()
            shutil.copy2(src, work.out(name))
            return {"file": name, "w": cw, "h": ch, "point_ms": int(t["point_ms"])}
        if t["style"] == "clouds":
            return clouds_stinger(b, work, cw, ch, suffix)
        if t["style"] == "slash":
            return slash_stinger(b, work, cw, ch, suffix)
        return panels_stinger(b, work, cw, ch, suffix)
    return build

STINGER_CLOUDS_MS = 900

def clouds_stinger(b, work, cw, ch, suffix):
    """Puffy clouds drift in, a cloud bank rises and covers the screen, then rolls off to the right."""
    import random
    p = b.palette; dur = 1.7
    fill, shade = p["cloud"], mix(p["cloud"], p["bg2"], 0.25)
    c = Comp(f"Stinger{suffix}", cw, ch, dur, work.proj(f"stinger{suffix}"))
    sx = cw / W
    for i, (x0, w) in enumerate(((260, 520), (1560, 600), (900, 420))):  # small clouds drifting up first
        x0, w = x0 * sx, w * min(1.0, sx * 1.4); h = w * 0.5
        c.shape(f"Puff {i}", cloud_svg(int(w), int(h), fill, shade, 40 + i), [w / 2, h / 2], [x0, ch + h], {
            "transform/position": LIB + f"[{x0}+{(-1) ** i * 60}*eo(time,0,0.9),{ch + h}-{ch * 0.55 + i * 90}*eio(time,{0.05 * i},0.75),0]",
            "transform/opacity": LIB + "(1-ramp(time,0.85,0.1))*100"})
    BW, BH = cw + 700, ch + 620
    def bank(seed, edge):
        body = (f'<defs><linearGradient id="b{seed}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{fill}"/>'
                f'<stop offset="1" stop-color="{shade}"/></linearGradient></defs><g fill="url(#b{seed})">')
        r2 = random.Random(seed)
        if edge == "top":
            body += f'<rect x="0" y="300" width="{BW}" height="{BH - 300}"/>'
            x = 0
            while x < BW:
                r = r2.uniform(150, 260); body += f'<circle cx="{x + r * 0.6:.0f}" cy="{300 + r2.uniform(-40, 60):.0f}" r="{r:.0f}"/>'; x += r * 1.1
        else:  # left edge bumps
            body += f'<rect x="300" y="0" width="{BW - 300}" height="{BH}"/>'
            y = 0
            while y < BH:
                r = r2.uniform(150, 260); body += f'<circle cx="{300 + r2.uniform(-40, 60):.0f}" cy="{y + r * 0.6:.0f}" r="{r:.0f}"/>'; y += r * 1.1
        return svg(BW, BH, body + "</g>")
    cut = STINGER_CLOUDS_MS / 1000
    # bank 1 rises from the bottom (bumpy top edge) and covers the canvas before the cut
    for name, seed, op, t0, d in (("Bank rising (back)", 11, 70, 0.22, 0.6), ("Bank rising", 12, 100, 0.3, 0.55)):
        c.shape(name, bank(seed, "top"), [BW / 2, 0], [cw / 2, ch + 80], {
            "transform/position": LIB + f"[{cw / 2},{ch + 80}-{ch + 420}*eio(time,{t0},{d}),0]",
            "transform/opacity": LIB + f"(time<{cut})?{op}:0"})
    # bank 2 takes over at the cut (same colour, invisible swap) and rolls off to the right
    c.shape("Bank leaving", bank(13, "left"), [0, BH / 2], [-300, ch / 2], {
        "transform/position": LIB + f"[-300+{cw + 400}*eio(time,{cut + 0.08},0.6),{ch / 2},0]",
        "transform/opacity": LIB + f"(time>={cut})?100:0"})
    sfx = Sfx(dur)
    sfx.put(0.15, sfx.whoosh(0.7, True), 0.45, -0.3)
    sfx.put(cut + 0.05, sfx.whoosh(0.6, False), 0.35, 0.5)
    out = video(c, work, f"stinger{suffix}.webm", alpha=True, audio=sfx)
    out["point_ms"] = STINGER_CLOUDS_MS
    return out

STINGER_SLASH_MS = 650

def slash_stinger(b, work, cw, ch, suffix):
    """Three slanted bands sweep across (surface, primary, background), the logo shows at the cut,
    then the bands leave to the right, top one first."""
    p = b.palette; dur = 1.45; cut = STINGER_SLASH_MS / 1000
    c = Comp(f"Stinger{suffix}", cw, ch, dur, work.proj(f"stinger{suffix}"))
    k = ch * 0.45; bw = cw + k  # a band at x=-k covers the whole canvas
    span = bw + k
    for name, col, t_in, t_out in (("Band dark", p["surface"], 0.0, 0.17), ("Band primary", p["primary"], 0.07, 0.11),
                                   ("Band bg", p["bg"], 0.14, 0.05)):
        c.shape(name, slant(bw, ch, col), [0, 0], [-span, 0], {
            "transform/position": LIB + f"[-{span:.0f}+{span - k:.0f}*eio(time,{t_in},0.45)+{span + k:.0f}*eio(time,{cut + t_out},0.45),0,0]"})
    for i in range(4):  # stripes riding just ahead of the bands
        x0, y0 = -300 - i * 70, ch * (0.12 + 0.2 * i)
        c.shape(f"Edge {i}", slant(30, ch * 0.16, p["accent"]), [0, 0], [x0, y0], {
            "transform/position": LIB + f"[{x0}+{cw + 600}*eio(time,{0.02 + 0.03 * i},0.6),{y0:.0f},0]",
            "transform/opacity": LIB + f"(1-ramp(time,{cut - 0.05},0.1))*100"})
    add_logo(c, b, [cw / 2, ch / 2], 240 * min(1, cw / W * 1.6), k="0.9+0.1*eo(time,0.5,0.25)", exprs={
        "transform/opacity": LIB + f"(ramp(time,0.5,0.1)-ramp(time,{cut + 0.05},0.1))*100"})
    sfx = Sfx(dur)
    sfx.put(0.0, sfx.whoosh(0.5, True), 0.5, -0.6)
    sfx.put(cut + 0.05, sfx.whoosh(0.5, False), 0.4, 0.6)
    out = video(c, work, f"stinger{suffix}.webm", alpha=True, audio=sfx)
    out["point_ms"] = STINGER_SLASH_MS
    return out

def panels_stinger(b, work, cw, ch, suffix):
    p = b.palette; dur = 1.3
    c = Comp(f"Stinger{suffix}", cw, ch, dur, work.proj(f"stinger{suffix}"))
    for name, col, t_in, t_out in (("Panel primary", p["primary"], 0.0, 0.80), ("Panel bg", p["bg"], 0.08, 0.72)):
        c.shape(name, svg(cw, ch, f'<rect width="{cw}" height="{ch}" fill="{col}"/>'), [0, 0], [0, 0], {
            "transform/position": LIB + f"[-{cw}*(1-eio(time,{t_in},0.5))+{cw}*eio(time,{t_out},0.48),0,0]"})
    add_logo(c, b, [cw / 2, ch / 2], 220, k="0.92+0.08*eo(time,0.42,0.3)", exprs={
        "transform/opacity": LIB + "(ramp(time,0.42,0.12)-ramp(time,0.70,0.1))*100"})
    sfx = Sfx(dur)
    sfx.put(0.0, sfx.whoosh(0.55, True), 0.5, -0.5)
    sfx.put(0.72, sfx.whoosh(0.5, False), 0.4, 0.5)
    return video(c, work, f"stinger{suffix}.webm", alpha=True, audio=sfx)

# ---------------------------------------------------------------- lower third
def lower_third(b, work):
    p = b.palette; f = b.fonts; dur = 7.0
    sub = b.tagline or "@" + b.handle
    wn, ws = measure(b, work, [(b.name, f["heading"], 52, f["heading_style"]), (sub, f["body"], 28, "Regular")])
    pw = max(420, int(max(wn, ws)) + 84)
    Wl, Hl = pw + 60, 170
    c = Comp("Lower third", Wl, Hl, dur, work.proj("lower_third"))
    out = "(1-eio(time,5.9,0.45))"
    c.shape("Panel", box(b, pw, 112, b["style"]["radius"], p["surface"], 0.94, "#ffffff", 1.5, 0.08), [0, 56], [30, 85], {
        "transform/scale": LIB + f"[eo(time,0.15,0.5)*{out}*100,100,100]"})
    c.shape("Accent", rrect(6, 112, 3, p["primary"]), [3, 56], [30, 85], {
        "transform/scale": LIB + f"[100,eo(time,0,0.35)*(1-eio(time,6.3,0.3))*100,100]"})
    for name, text, y, size, font, col, style, t0 in (
            ("Name", b.name, 80, 52, f["heading"], p["text"], f["heading_style"], 0.45),
            ("Tagline", sub, 122, 28, f["body"], p["muted"], "Regular", 0.6)):
        c.text(name, text, [64, y], size, font, col, style=style, justify="left", exprs={
            "transform/opacity": LIB + f"(ramp(time,{t0},0.25)-ramp(time,5.7,0.2))*100",
            "transform/position": LIB + f"[64-18*(1-eo(time,{t0},0.45)),{y},0]"})
    return video(c, work, "lower_third.webm", alpha=True)

# ---------------------------------------------------------------- socials
def socials_rotator(b, work):
    """One social at a time: icon pops, handle slides out of it, then hands over to the next."""
    p = b.palette; f = b.fonts
    S = 4.0 if b["style"]["motion"] == "calm" else 3.0
    socials = b.socials; n = len(socials)
    widths = measure(b, work, [(s["handle"], f["body"], 30, "Medium") for s in socials])
    Wr, Hr, D = 40 + 72 + int(max(widths)) + 60, 96, 72
    c = Comp("Socials rotator", Wr, Hr, n * S, work.proj("socials_rotator"))
    for k, (s, tw) in enumerate(zip(socials, widths)):
        t0, t1 = k * S, (k + 1) * S
        on = f"(time>={t0}&&time<{t1})?100:0"
        pill_w = D / 2 + 20 + tw + 30
        c.shape(f"{k} pill", box(b, pill_w, 60, 30, p["surface"], 0.92, "#ffffff", 1.5, 0.08), [0, 30], [48, 48], {
            "transform/scale": LIB + f"[eo(time,{t0 + 0.15},0.45)*(1-eio(time,{t1 - 0.6},0.4))*100,100,100]",
            "transform/opacity": on})
        c.text(f"{k} handle", s["handle"], [48 + D / 2 + 16, 59], 30, f["body"], p["text"], style="Medium",
               justify="left", exprs={
                   "transform/opacity": LIB + f"(ramp(time,{t0 + 0.4},0.25)-ramp(time,{t1 - 0.75},0.2))*100",
                   "transform/position": LIB + f"[{48 + D / 2 + 16}-14*(1-eo(time,{t0 + 0.4},0.4)),59,0]"})
        k_icon = f"eo(time,{t0},0.35)*(1-eio(time,{t1 - 0.3},0.28))"
        c.shape(f"{k} circle", svg(D, D, f'<circle cx="{D/2}" cy="{D/2}" r="{D/2 - 1.5}" fill="{p["surface"]}" '
                                         f'stroke="{p["primary"]}" stroke-width="3"/>'), [D / 2, D / 2], [48, 48], {
            "transform/scale": LIB + f"var k={k_icon};[k*100,k*100,100]", "transform/opacity": on})
        c.shape(f"{k} {s['platform']}", glyph(s["platform"], 32, p["text"]), [16, 16], [48, 48], {
            "transform/scale": LIB + f"var k={k_icon};[k*100,k*100,100]", "transform/opacity": on})
    return video(c, work, "socials_rotator.webm", alpha=True)

def socials_row(b, work):
    """All socials in one centred row (for Starting / BRB / Ending)."""
    p = b.palette; f = b.fonts
    labels = b["style"]["social_labels"]
    widths = measure(b, work, [(s["handle"], f["body"], 28, "Medium") for s in b.socials])
    if labels:  # "YouTube :" over each handle; the column is as wide as the wider of the two
        lw = measure(b, work, [(PLATFORM_NAMES[s["platform"]] + " :", f["body"], 20, "Medium") for s in b.socials])
        widths = [max(a_, b_) for a_, b_ in zip(widths, lw)]
    D, GAP, SEP = 48, 14, 48
    total = sum(D + GAP + w for w in widths) + SEP * (len(widths) - 1)
    Wr, Hr = int(total) + 40, 72
    c = Comp("Socials row", Wr, Hr, 1, work.proj("socials_row"))
    pill = b["style"]["background"] == "sky"  # light, busy backgrounds: put the row on a soft pill
    if pill:
        c.shape("Backing", rrect(Wr, Hr, Hr / 2, p["surface"], 0.85, "#FFFFFF", 2, 0.5), [0, 0], [0, 0])
    x = 20
    for i, (s, w) in enumerate(zip(b.socials, widths)):
        c.shape(f"{i} {s['platform']} circle", svg(D, D, f'<circle cx="{D/2}" cy="{D/2}" r="{D/2 - 1}" fill="{p["surface"]}" '
                                                    f'stroke="{p["primary"]}" stroke-width="2"/>'), [D / 2, D / 2], [x + D / 2, 36])
        c.shape(f"{i} {s['platform']}", glyph(s["platform"], 22, p["text"]), [11, 11], [x + D / 2, 36])
        if labels:
            c.text(f"{i} {s['platform']} label", PLATFORM_NAMES[s["platform"]] + " :", [x + D + GAP, 30], 20, f["body"],
                   p["primary"], style="Medium", justify="left")
        c.text(f"{i} {s['platform']} handle", s["handle"], [x + D + GAP, 58 if labels else 46], 28, f["body"], p["text"],
               style="Medium", justify="left", **({} if pill else text_outline(b, 28)))
        if labels and s is not b.socials[-1]:
            c.shape(f"{i} {s['platform']} divider", svg(2, 44, f'<rect width="2" height="44" fill="{p["muted"]}" fill-opacity="0.45"/>'),
                    [1, 22], [x + D + GAP + w + SEP / 2, 36])
        x += D + GAP + w + SEP
    return still(c, work, "socials_row.png")

def socials_col(b, work):
    """All socials stacked and centred (vertical canvas: Starting / BRB / Ending)."""
    p = b.palette; f = b.fonts
    widths = measure(b, work, [(s["handle"], f["body"], 34, "Medium") for s in b.socials])
    D, GAP, ROW = 56, 18, 76
    Wc = int(D + GAP + max(widths) + 72); Hc = ROW * len(b.socials) + 24
    c = Comp("Socials column", Wc, Hc, 1, work.proj("socials_col"))
    pill = b["style"]["background"] == "sky"
    if pill:
        c.shape("Backing", rrect(Wc, Hc, 36, p["surface"], 0.85, "#FFFFFF", 2, 0.5), [0, 0], [0, 0])
    for i, s in enumerate(b.socials):
        y = 12 + ROW * i + ROW / 2
        c.shape(f"{i} {s['platform']} circle", svg(D, D, f'<circle cx="{D/2}" cy="{D/2}" r="{D/2 - 1}" fill="{p["surface"]}" '
                                                    f'stroke="{p["primary"]}" stroke-width="2"/>'), [D / 2, D / 2], [36 + D / 2, y])
        c.shape(f"{i} {s['platform']}", glyph(s["platform"], 26, p["text"]), [13, 13], [36 + D / 2, y])
        c.text(f"{i} {s['platform']} handle", s["handle"], [36 + D + GAP, y + 12], 34, f["body"], p["text"], style="Medium",
               justify="left", **({} if pill else text_outline(b, 34)))
    return still(c, work, "socials_col.png")

# ---------------------------------------------------------------- frames and panels (static PNG)
def cam_frame_angular(b, work, size_name, iw, ih):
    """Square frame with heavy corner brackets and a slanted name plate ("/// HANDLE") under the
    bottom-right corner. The camera sits at (inset, inset) inside the PNG."""
    p = b.palette; s = b["style"]["stroke"]; f = b.fonts
    g = 18 if b["style"]["frame_glow"] else 0
    sm = size_name == "sm"
    tab_h, size = (40, 24) if sm else (54, 34)
    text = b.handle.upper()
    (tw,) = measure(b, work, [(text, f["heading"], size, f["heading_style"])])
    sk = tab_h * 0.45
    tab_w = 3 * 16 + 14 + tw + 26
    fw, fh = iw + 2 * s + 2 * g, ih + 2 * s + 2 * g + tab_h * 0.65
    c = Comp(f"Cam frame {size_name}", int(fw), int(fh), 1, work.proj(f"cam_frame_{size_name}"))
    rect = lambda width, col, op: (f'<rect x="{g + s / 2}" y="{g + s / 2}" width="{iw + s}" height="{ih + s}" fill="none" '
                                   f'stroke="{col}" stroke-opacity="{op}" stroke-width="{width}"/>')
    body = ""
    if g:
        body += rect(s + 30, p["primary"], 0.05) + rect(s + 18, p["primary"], 0.10) + rect(s + 8, p["primary"], 0.18)
    body += rect(s, p["primary"], 1)
    L, t = min(iw, ih) * (0.16 if sm else 0.12), s * 2.6  # corner brackets, top-left and bottom-right
    x0, y0, x1, y1 = g, g, g + iw + 2 * s, g + ih + 2 * s
    body += (f'<path d="M{x0},{y0 + L} V{y0} H{x0 + L}" fill="none" stroke="{p["primary"]}" stroke-width="{t}" stroke-linecap="square"/>'
             f'<path d="M{x1},{y1 - L} V{y1} H{x1 - L}" fill="none" stroke="{p["primary"]}" stroke-width="{t}" stroke-linecap="square"/>')
    c.shape("Frame", svg(int(fw), int(fh), body), [0, 0], [0, 0])
    tx, ty = x1 - tab_w - sk - L * 0.4, y1 - tab_h * 0.35
    plate = (f'<polygon points="{sk:.1f},1 {tab_w + sk - 1:.1f},1 {tab_w - 1:.1f},{tab_h - 1} 1,{tab_h - 1}" fill="{p["bg"]}" '
             f'fill-opacity="0.95" stroke="{p["primary"]}" stroke-width="2"/>')
    c.shape("Plate", svg(round(tab_w + sk), tab_h, plate), [0, 0], [tx, ty])
    for i in range(3):
        c.shape(f"Plate slash {i}", slant(7, tab_h * 0.5, p["primary"]), [0, 0], [tx + sk + 10 + i * 16, ty + tab_h * 0.25])
    c.text("Handle", text, [tx + sk + 10 + 3 * 16 + 14, ty + tab_h / 2 + size * 0.36], size, f["heading"], p["text"],
           style=f["heading_style"], justify="left")
    out = still(c, work, f"cam_frame_{size_name}.png")
    out["inset"] = g + s
    return out

def cam_frame_panel(b, work, size_name, iw, ih):
    """Comic panel: square white ink border, a hard offset shadow in the primary colour on the right and
    bottom, and a caption box with the handle on the bottom edge. The camera sits at (stroke, stroke)."""
    p = b.palette; s = b["style"]["stroke"]; f = b.fonts
    sm = size_name != "lg"
    d, tab_h, size = (10, 36, 22) if sm else (16, 50, 30)
    text = "@" + b.handle.upper()
    (tw,) = measure(b, work, [(text, f["heading"], size, f["heading_style"])])
    tab_w = tw + 30
    ow, oh = iw + 2 * s, ih + 2 * s
    fw, fh = ow + d, oh + max(d, tab_h / 2) + 4
    c = Comp(f"Cam frame {size_name}", int(fw), int(fh), 1, work.proj(f"cam_frame_{size_name}"))
    body = (f'<rect x="{ow}" y="{d}" width="{d}" height="{oh}" fill="{p["primary"]}"/>'
            f'<rect x="{d}" y="{oh}" width="{ow}" height="{d}" fill="{p["primary"]}"/>'
            f'<rect x="{s / 2}" y="{s / 2}" width="{iw + s}" height="{ih + s}" fill="none" stroke="#FFFFFF" stroke-width="{s}"/>')
    c.shape("Frame", svg(int(fw), int(fh), body), [0, 0], [0, 0])
    tx, ty = s + 18, oh - tab_h / 2
    c.shape("Caption", svg(int(tab_w), tab_h, f'<rect x="1.5" y="1.5" width="{tab_w - 3}" height="{tab_h - 3}" fill="{p["primary"]}" '
                                              f'stroke="{p["outline"]}" stroke-width="3"/>'), [0, 0], [tx, ty])
    c.text("Handle", text, [tx + 15, ty + tab_h / 2 + size * 0.38], size, f["heading"], "#FFFFFF",
           style=f["heading_style"], justify="left")
    out = still(c, work, f"cam_frame_{size_name}.png")
    out["inset"] = s
    return out

def cam_frame(size_name, iw, ih):
    """Frame drawn around a webcam of iw x ih. The camera sits at (stroke, stroke) inside the PNG.
    The corner radius is capped so the square camera corners never poke out of the stroke."""
    def build(b, work):
        if b["style"]["frame"] == "angular":
            return cam_frame_angular(b, work, size_name, iw, ih)
        if b["style"]["frame"] == "panel":
            return cam_frame_panel(b, work, size_name, iw, ih)
        p = b.palette; s = b["style"]["stroke"]; f = b.fonts
        r = min(b["style"]["radius"], 2.4 * s)
        g = 18 if b["style"]["frame_glow"] else 0   # room for the soft glow around the frame
        tab_h = 34 if size_name == "sm" else 40
        fw, fh = iw + 2 * s + 2 * g, ih + 2 * s + 2 * g + max(0, tab_h // 2 - g)
        c = Comp(f"Cam frame {size_name}", int(fw), int(fh), 1, work.proj(f"cam_frame_{size_name}"))
        line = lambda width, col, op: (f'<rect x="{g + s / 2}" y="{g + s / 2}" width="{iw + s}" height="{ih + s}" rx="{r + s / 2}" '
                                       f'fill="none" stroke="{col}" stroke-opacity="{op}" stroke-width="{width}"/>')
        body = ""
        if g:
            body += line(s + 34, p["primary"], 0.06) + line(s + 22, p["primary"], 0.10) + line(s + 10, p["primary"], 0.18)
        body += line(s, p["primary"], 1)
        if g:  # thin light inner edge, like a candy rim
            body += (f'<rect x="{g + s - 1}" y="{g + s - 1}" width="{iw + 2}" height="{ih + 2}" rx="{r}" fill="none" '
                     f'stroke="#FFFFFF" stroke-opacity="0.75" stroke-width="2"/>')
        c.shape("Frame", svg(int(fw), int(fh), body), [0, 0], [0, 0])
        size = 18 if size_name == "sm" else 22
        (tw,) = measure(b, work, [("@" + b.handle, f["body"], size, "Medium")])
        tab_w = tw + 32
        ty = g + ih + 2 * s - tab_h / 2
        c.shape("Tab", rrect(tab_w, tab_h, tab_h / 2, p["surface"], 1, p["primary"], 1.5), [0, 0], [g + s + 14, ty])
        c.text("Handle", "@" + b.handle, [g + s + 14 + 16, ty + tab_h / 2 + size * 0.36], size, f["body"], p["text"],
               style="Medium", justify="left")
        out = still(c, work, f"cam_frame_{size_name}.png")
        out["inset"] = g + s
        return out
    return build

def chat_panel(b, work):
    p = b.palette; f = b.fonts; Wc, Hc = 480, 720
    c = Comp("Chat panel", Wc, Hc, 1, work.proj("chat_panel"))
    if b["style"]["frame"] == "angular":  # cut-corner panel with a slanted "CHAT" tab on top
        cut = 34
        c.shape("Panel", cut_rect(Wc, Hc - 24, cut, p["bg"], 0.82, p["primary"], 4), [0, 0], [0, 24])
        tab_w, tab_h, sk = 210, 56, 56 * 0.45
        tab = (f'<polygon points="{sk:.1f},2 {tab_w + sk - 2:.1f},2 {tab_w - 2:.1f},{tab_h - 2} 2,{tab_h - 2}" fill="{p["bg"]}" '
               f'stroke="{p["primary"]}" stroke-width="3"/>')
        c.shape("Tab", svg(round(tab_w + sk), tab_h, tab), [0, 0], [cut - 6, 0])
        twitch = any(s_["platform"] == "twitch" for s_ in b.socials)
        tx = cut - 6 + sk + 14
        if twitch:
            c.shape("Twitch", glyph("twitch", 30, p["primary"]), [15, 15], [tx + 15, tab_h / 2])
            tx += 42
        c.text("Header", "CHAT", [tx, tab_h / 2 + 13], 36, f["heading"], p["text"], style=f["heading_style"], justify="left")
        for i in range(3):
            c.shape(f"Corner slash {i}", slant(14, 26, p["primary"]), [0, 0], [Wc - 150 + i * 26, Hc - 20])
        return still(c, work, "chat_panel.png")
    c.shape("Panel", rrect(Wc, Hc, b["style"]["radius"], p["surface"], 0.9, "#ffffff", 1.5, 0.08), [0, 0], [0, 0])
    c.shape("Dot", svg(10, 10, f'<circle cx="5" cy="5" r="5" fill="{p["accent"]}"/>'), [5, 5], [30, 40])
    c.text("Header", "CHAT", [46, 48], 22, f["body"], p["muted"], justify="left", tracking=120)
    c.shape("Rule", svg(Wc - 40, 2, f'<rect width="{Wc - 40}" height="1.5" fill="#ffffff" fill-opacity="0.08"/>'), [0, 0], [20, 70])
    return still(c, work, "chat_panel.png")

def label(b, work):
    """'Latest' pill for the gameplay scene; the event-list widget sits on its right part."""
    p = b.palette; f = b.fonts; Wl, Hl = 420, 56
    c = Comp("Label", Wl, Hl, 1, work.proj("label"))
    c.shape("Pill", box(b, Wl, Hl, Hl / 2, p["surface"], 0.92, "#ffffff", 1.5, 0.08), [0, 0], [0, 0])
    c.shape("Accent", rrect(4, 24, 2, p["primary"]), [2, 12], [22, 28])
    c.text("Text", "LATEST", [34, 35], 18, f["body"], p["muted"], justify="left", tracking=100)
    return still(c, work, "label.png")

def brand_tag(b, work):
    p = b.palette; f = b.fonts
    (tw,) = measure(b, work, [(b.name, f["heading"], 30, f["heading_style"])])
    Wt, Ht = int(56 + 14 + tw + 8), 64
    c = Comp("Brand tag", Wt, Ht, 1, work.proj("brand_tag"))
    add_logo(c, b, [28, 32], 56)
    c.text("Name", b.name, [56 + 14, 43], 30, f["heading"], p["text"], style=f["heading_style"], justify="left",
           **text_outline(b, 30))
    return still(c, work, "brand_tag.png")

def sticker(b, work):
    """The brand logo as a big standalone sticker, for a picture slot a brand places itself (layout.scenes)."""
    p_ = b["layout"]["scenes"]
    w, h = next((s["w"], s["h"]) for items in p_.values() for src, s in items.items()
                if src == "Sticker" and s and "w" in s)
    c = Comp("Sticker", w, h, 1, work.proj("sticker"))
    lw, lh = logo_size(b["logo_path"]) if (b["logo_path"] or "").lower().endswith(".svg") else (1, 1)
    add_logo(c, b, [w / 2, h / 2], min(w, h * lw / lh) * 0.92)  # as wide as fits, keeping the logo's shape
    return still(c, work, "sticker.png")

def handle_tag(b, work):
    """Big lettered "@HANDLE" for the bottom of the cozy Just Chatting scene."""
    f = b.fonts; size = 72; text = "@" + b.handle.upper()
    (tw,) = measure(b, work, [(text, f["heading"], size, f["heading_style"])])
    d = size * 0.055
    Wt, Ht = int(tw + size * 0.5 + d), int(size * 1.4)
    c = Comp("Handle tag", Wt, Ht, 1, work.proj("handle_tag"))
    comic_text(c, b, "Handle", text, [(Wt - d) / 2, size * 1.08], size)
    return still(c, work, "handle_tag.png")

def set_param_default(html, key, value):
    """Rewrite `params.get('<key>') || '<default>'` so the page behaves as if ?<key>=<value> was given.
    None when the page has no such line."""
    rx = re.compile(r"""(params\.get\(\s*['"]""" + re.escape(key) + r"""['"]\s*\)\s*\|\|\s*)(['"])[\w-]*\2""")
    if not rx.search(html):
        return None
    return rx.sub(lambda m: f"{m.group(1)}{m.group(2)}{value}{m.group(2)}", html)
SCREEN_REF = re.compile(r"""['"(]([\w][\w./-]*\.(?:png|jpe?g|webp|gif|svg|webm|mp4|mp3|ogg|wav|ttf|otf|woff2?|css|js|html?))['")]""", re.I)

def screen_files(src, root):
    """Every file under `root` that page `src` references, following linked pages, scripts and styles
    (a router page that opens start.html / end.html brings their images and fonts along)."""
    seen, todo = set(), [src]
    while todo:
        page = todo.pop()
        text = open(page, encoding="utf-8", errors="replace").read()
        for ref in SCREEN_REF.findall(text):
            p_ = os.path.normpath(os.path.join(os.path.dirname(page), ref))
            if p_.startswith(root + os.sep) and os.path.isfile(p_) and p_ not in seen and p_ != src:
                seen.add(p_)
                if p_.lower().endswith((".html", ".htm", ".css", ".js")):
                    todo.append(p_)
    return sorted(seen)

def screens_html(b, work):
    """The streamer's own HTML screens (brand.screens.html), bundled for an OBS local-file browser source:
    the files it references (relative paths) are copied next to it, Google Fonts links are swapped for the
    brand's bundled heading font, and one copy per screen is written with that screen's mode as the
    default (OBS's Local file box can't take ?mode=...)."""
    import shutil
    src = b["screens"]["html"]; root = os.path.dirname(src)
    html = open(src, encoding="utf-8").read()
    out_dir = work.out("screens")
    shutil.rmtree(out_dir, ignore_errors=True); os.makedirs(out_dir)
    bundled = set()
    for p_ in screen_files(os.path.normpath(src), os.path.normpath(root)):
        bundled.add(os.path.relpath(p_, root).replace(os.sep, "/").lower())
        dst = os.path.join(out_dir, os.path.relpath(p_, root))
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(p_, dst)
    html = re.sub(r'<link[^>]+fonts\.(?:googleapis|gstatic)\.com[^>]*>\s*', "", html)
    face = ""
    for ff in b.fonts["files"]:
        os.makedirs(os.path.join(out_dir, "fonts"), exist_ok=True)
        shutil.copy2(os.path.join(b.dir, ff), os.path.join(out_dir, "fonts"))
        if ff.lower().endswith((".ttf", ".otf")):
            face += f"@font-face{{font-family:'{b.fonts['heading']}';src:url('fonts/{os.path.basename(ff)}')}}"
    if face:
        html = re.sub(r"<head>", lambda m: f"<head>\n<style>{face}</style>", html, count=1, flags=re.I)
    variants = {"": {}}  # file suffix -> extra params baked in
    if b["vertical"] and b["screens"].get("vertical"):  # the page's own portrait layout, e.g. {"layout": "vertical"}
        variants["_v"] = b["screens"]["vertical"]
    pages = {}
    for kind, mode in b["screens"]["modes"].items():
        for suffix, extra in variants.items():
            page = html
            for key, value in {"mode": mode, **extra}.items():
                page = set_param_default(page, key, value)
                if page is None:
                    raise SystemExit(f"screens.html: can't find params.get('{key}') || '...' to set {key}={value}")
            name = f"{mode}{suffix}.html"
            if name.lower() in bundled:  # the page links a file of that name (e.g. a router to start.html)
                name = "screen_" + name
            with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
                fh.write(page)
            pages[kind + suffix] = "screens/" + name
    return {"file": pages["starting"], "w": W, "h": H, "kind": "html", "pages": pages}

VW, VH = 1080, 1920  # vertical canvas (Aitum Vertical default, as in the reference collection)

ASSETS = {
    "screen_starting": screen("starting"),
    "screen_brb": screen("brb"),
    "screen_ending": screen("ending"),
    "bg_loop": bg_loop(),
    "stinger": stinger(),
    "lower_third": lower_third,
    "socials_rotator": socials_rotator,
    "socials_row": socials_row,
    "cam_frame_lg": cam_frame("lg", 1280, 720),
    "cam_frame_sm": cam_frame("sm", 384, 216),
    "chat_panel": chat_panel,
    "label": label,
    "brand_tag": brand_tag,
    # vertical canvas; built only when brand.vertical is on
    "screen_starting_v": screen("starting", VW, VH, "_v"),
    "screen_brb_v": screen("brb", VW, VH, "_v"),
    "screen_ending_v": screen("ending", VW, VH, "_v"),
    "bg_loop_v": bg_loop(VW, VH, "_v"),
    "stinger_v": stinger(VW, VH, "_v"),
    "socials_col": socials_col,
}
# built only when the brand asks for them
_html_v = lambda b: bool(b.get("screens") and b["screens"].get("vertical"))
OPTIONAL = {"screens_html": lambda b: bool(b.get("screens")),
            "handle_tag": lambda b: b["layout"]["just_chatting"] == "cozy",
            "cam_frame_tall": lambda b: b["layout"]["gameplay_cam"] == "top_left",
            # the brand's own portrait pages replace the rendered vertical screens
            "screen_starting_v": lambda b: not _html_v(b), "screen_brb_v": lambda b: not _html_v(b),
            "screen_ending_v": lambda b: not _html_v(b)}
ASSETS["screens_html"] = screens_html
ASSETS["handle_tag"] = handle_tag
# portrait cam: 3:4 288x384 for layout.gameplay_cam top_left, or the size a brand's layout.scenes override gives it
ASSETS["cam_frame_tall"] = lambda b, work: cam_frame("tall", *b["layout"]["tall_cam"])(b, work)
OPTIONAL["cam_frame_tall"] = lambda b: (b["layout"]["gameplay_cam"] == "top_left"
                                        or "Webcam Frame (tall)" in layout_refs(b))
ASSETS["sticker"] = sticker
OPTIONAL["sticker"] = lambda b: "Sticker" in layout_refs(b)
VERTICAL_ASSETS = {k for k in ASSETS if k.endswith("_v") or k == "socials_col"}
