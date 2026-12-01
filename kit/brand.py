"""Load and validate brands/<slug>/brand.json."""
import json, os, re, sys

LOGOS = os.path.join(os.path.dirname(__file__), "logos")
PLATFORMS = sorted(f[:-4] for f in os.listdir(LOGOS) if f.endswith(".svg"))
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
PALETTE_KEYS = ("bg", "surface", "primary", "accent", "text", "muted")

class Brand(dict):
    __getattr__ = dict.__getitem__

def fail(msg):
    sys.exit(f"brand.json: {msg}")

def load(folder):
    folder = os.path.abspath(folder)
    path = os.path.join(folder, "brand.json")
    if not os.path.exists(path):
        fail(f"not found in {folder}")
    b = Brand(json.load(open(path, encoding="utf-8")))
    b["dir"] = folder
    b["slug"] = os.path.basename(folder)
    for k in ("name", "handle", "palette", "fonts", "socials"):
        if k not in b:
            fail(f"missing '{k}'")
    for k in PALETTE_KEYS:
        v = b.palette.get(k)
        if not (isinstance(v, str) and HEX.match(v)):
            fail(f"palette.{k} must be a hex colour like #1A2B3C (got {v!r})")
    for s in b.socials:
        if s.get("platform") not in PLATFORMS:
            fail(f"social platform {s.get('platform')!r} unknown; use one of {PLATFORMS} "
                 f"(add an SVG to kit/logos for more)")
        if not s.get("handle"):
            fail(f"social {s['platform']} needs a handle")
    if len(b.socials) > 7:
        fail("keep it to 7 socials or fewer (they share one row)")
    for k in ("bg2", "outline", "cloud", "sparkle"):
        v = b.palette.get(k)
        if v is not None and not (isinstance(v, str) and HEX.match(v)):
            fail(f"palette.{k} must be a hex colour")
    b.palette.setdefault("bg2", b.palette["bg"])
    b.palette.setdefault("outline", b.palette["primary"])
    b.palette.setdefault("cloud", "#FFFFFF")
    b.palette.setdefault("sparkle", "#FFFFFF")
    b.setdefault("tagline", "")
    # kit label: names the collection, files and stingers ("<name> <variant> Brand Kit"), so two looks
    # for one streamer never overwrite each other. The on-screen name stays b.name.
    b["label"] = f"{b['name']} {b['variant']}".strip() if b.get("variant") else b["name"]
    b.setdefault("style", {})
    b["style"] = {"radius": 14, "stroke": 3, "motion": "calm", "background": "glow", "title": "clean",
                  "frame_glow": False, "screen_logo": True, "frame": "round", "social_labels": False, **b["style"]}
    for key, ok in (("motion", ("calm", "lively")), ("background", ("glow", "sky", "pitch", "halftone", "track")),
                    ("title", ("clean", "bubble", "sport", "comic")), ("frame", ("round", "angular", "panel"))):
        if b["style"][key] not in ok:
            fail(f"style.{key} must be one of {ok}")
    b["layout"] = {"just_chatting": "framed", "chat": "panel", "chat_on_screens": False,
                   "vertical_react": "content_top", "gameplay_cam": "bottom_left", "tall_cam": [288, 384],
                   **b.get("layout", {})}
    if b["layout"]["vertical_react"] not in ("content_top", "cam_top"):
        fail("layout.vertical_react must be 'content_top' or 'cam_top'")
    for key, ok in (("just_chatting", ("framed", "fullcam", "cozy")), ("chat", ("panel", "floating")),
                    ("gameplay_cam", ("bottom_left", "top_right", "top_left"))):
        if b["layout"][key] not in ok:
            fail(f"layout.{key} must be one of {ok}")
    # Per-brand placements measured from a reference, applied over the generated layout (kit/layout.py:
    # apply_overrides). scenes: {scene: {source: {x,y,w,h,visible,fill,bounds,frame} | null (remove)}};
    # sources: {source: {w, h}} native size of browser widgets (e.g. a round goal instead of a bar).
    ov_scenes, ov_sources = b["layout"].get("scenes", {}), b["layout"].get("sources", {})
    if not (isinstance(ov_scenes, dict) and all(isinstance(v, dict) for v in ov_scenes.values())):
        fail("layout.scenes must map scene names to {source name: placement}")
    item_keys = {"x", "y", "w", "h", "visible", "fill", "bounds", "frame"}
    for scene, items in ov_scenes.items():
        for src, spec in items.items():
            if spec is not None and not (isinstance(spec, dict) and set(spec) <= item_keys):
                fail(f"layout.scenes.{scene}.{src}: use null or an object with {sorted(item_keys)}")
            if spec and "frame" in spec and not {"x", "y", "w", "h"} <= set(spec):
                fail(f"layout.scenes.{scene}.{src}: a framed webcam needs x, y, w and h")
    if not (isinstance(ov_sources, dict) and all(isinstance(v, dict) and set(v) == {"w", "h"} for v in ov_sources.values())):
        fail("layout.sources must map source names to {\"w\": ..., \"h\": ...}")
    # a portrait cam framed by "Webcam Frame (tall)" sets the size that frame is drawn for (default 3:4, 288x384)
    tall = {(s["w"], s["h"]) for items in ov_scenes.values() for s in items.values()
            if s and s.get("frame") == "Webcam Frame (tall)"}
    if len(tall) > 1:
        fail("every webcam using \"Webcam Frame (tall)\" must have the same w and h")
    if tall:
        b["layout"]["tall_cam"] = list(tall.pop())
    b.setdefault("vertical", True)  # 1080x1920 scenes for the Aitum Vertical canvas (hidden when it isn't installed)
    t = b["transition"] = {"style": "panels", **b.get("transition", {})}
    if t.get("file"):
        if not os.path.exists(os.path.join(folder, t["file"])):
            fail(f"transition.file {t['file']} not found next to brand.json")
        if "point_ms" not in t:
            fail("transition.file needs point_ms (when the stinger fully covers the screen)")
    elif t["style"] not in ("panels", "clouds", "slash"):
        fail("transition.style must be 'panels', 'clouds' or 'slash' (or give transition.file)")
    b.setdefault("text", {})
    b["text"] = {"starting": "Starting soon", "starting_sub": b["tagline"] or "@" + b["handle"],
                 "brb": "Be right back", "brb_sub": "Back in a moment",
                 "ending": "Thanks for watching", "ending_sub": "See you next stream", **b["text"]}
    logo = b.get("logo")
    if logo:
        lp = os.path.join(folder, logo)
        if not os.path.exists(lp):
            fail(f"logo file {logo} not found next to brand.json")
        if not lp.lower().endswith((".svg", ".png")):
            fail("logo must be .svg or .png")
        b["logo_path"] = lp
    else:
        b["logo_path"] = None
    av = b.get("avatar")  # transparent PNG of the streamer (or their character), shown on the screens
    if av:
        ap = os.path.join(folder, av)
        if not os.path.exists(ap):
            fail(f"avatar file {av} not found next to brand.json")
        if not ap.lower().endswith(".png"):
            fail("avatar must be a transparent .png")
        b["avatar_path"] = ap
    else:
        b["avatar_path"] = None
    b.setdefault("avatar_screens", ["starting"])
    sc = b.get("screens")  # the streamer's own HTML for Starting / BRB / Ending (OBS browser source)
    if sc:
        hp = os.path.normpath(os.path.join(folder, sc.get("html", "")))
        if not (sc.get("html") and hp.lower().endswith((".html", ".htm")) and os.path.exists(hp)):
            fail(f"screens.html {sc.get('html')!r} not found (path relative to brand.json)")
        v = sc.get("vertical")  # extra page params for the portrait copies, e.g. {"layout": "vertical"}
        if v is not None and not (isinstance(v, dict) and all(isinstance(x, str) for x in v.values())):
            fail('screens.vertical must map page parameters to values, e.g. {"layout": "vertical"}')
        b["screens"] = {"html": hp, "vertical": v,
                        "modes": {"starting": "start", "brb": "break", "ending": "end", **sc.get("modes", {})}}
    b.fonts.setdefault("files", [])
    b.fonts.setdefault("heading_style", "Bold")
    for f in b.fonts["files"]:
        if not os.path.exists(os.path.join(folder, f)):
            fail(f"font file {f} not found")
    return b

def layout_refs(b):
    """Source names placed by the brand's layout.scenes overrides (webcam frames included)."""
    items = [(src, spec) for sc in b["layout"].get("scenes", {}).values() for src, spec in sc.items() if spec is not None]
    return {src for src, _ in items} | {spec["frame"] for _, spec in items if spec.get("frame")}

def check_fonts(b, available):
    """EffectCraft must have the fonts to bake text into the assets."""
    for role in ("heading", "body"):
        fam = b.fonts.get(role)
        if fam not in available:
            fail(f"font '{fam}' ({role}) is not installed. Install it for Windows (right-click the "
                 f".ttf > Install for all users), or pick a bundled one: Inter, Noto Serif, JetBrains Mono.")

def obs_color(hex_, alpha=255):
    """OBS stores colours as ABGR integers."""
    r, g, b = int(hex_[1:3], 16), int(hex_[3:5], 16), int(hex_[5:7], 16)
    return (alpha << 24) | (b << 16) | (g << 8) | r
