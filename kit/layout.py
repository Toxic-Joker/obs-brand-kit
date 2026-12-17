"""The scene collection, described once. obs.py and streamlabs.py only translate this.

Structure follows the Tokyo Nights reference (Starting, Facecam/Gameplay, Just Chatting, BRB,
Match Reacts, Ending), cleaned up: each source exists once and is shared between scenes, alerts
live in one nested scene, mic/desktop audio are global devices. Coordinates are 1920x1080 pixels.
"""
from .brand import layout_refs

W, H = 1920, 1080

# Placeholder widget URLs. about:blank renders transparent, so nothing shows until the
# streamer pastes their own link; the text after # says which link goes there.
def placeholder(what):
    return f"about:blank#PASTE_YOUR_{what}_URL"

# Streamlabs widget type ids (stream-labs/desktop app/services/widgets/widgets-data.ts)
SL_ALERT_BOX, SL_CHAT_BOX, SL_EVENT_LIST, SL_VIEWER_COUNT, SL_SUB_GOAL = 0, 6, 7, 9, 15
SL_TIP_GOAL, SL_BITS_GOAL = 1, 4

def chat_size(b):
    """Chat widget size (px). Cozy: square, placed by its bottom edge (messages stack upwards and may run
    off the top of the canvas, as in the reference)."""
    own = b["layout"].get("sources", {}).get("Chat Box")
    if own:
        return own["w"], own["h"]
    return (440, 440) if b["layout"]["just_chatting"] == "cozy" else (448, 620)

def goal_size(b):
    return (400, 100) if b["layout"]["just_chatting"] == "cozy" else (600, 72)

def sources(b, a):
    """name -> source spec. `a` is the asset manifest (file, w, h per asset)."""
    S = {}
    def media(name, key, loop=True, clear_end=False):
        S[name] = {"kind": "media", "asset": key, "loop": loop, "clear_end": clear_end, "w": a[key]["w"], "h": a[key]["h"]}
    def image(name, key):
        S[name] = {"kind": "image", "asset": key, "w": a[key]["w"], "h": a[key]["h"]}
    def browser(name, what, w, h, sl=None, audio=False):
        S[name] = {"kind": "browser", "url": placeholder(what), "w": w, "h": h, "sl_widget": sl, "audio": audio}

    media("Starting Soon (bg)", "screen_starting")
    media("Be Right Back (bg)", "screen_brb")
    media("Ending (bg)", "screen_ending")
    if "screens_html" in a:  # the streamer's own HTML screens; Streamlabs falls back to the rendered loop
        for name, kind in (("Starting Soon (bg)", "starting"), ("Be Right Back (bg)", "brb"), ("Ending (bg)", "ending")):
            S[name] = {"kind": "html", "file": a["screens_html"]["pages"][kind], "w": W, "h": H,
                       "fallback": "screen_" + kind}
    if "handle_tag" in a:
        image("Handle Tag", "handle_tag")
    media("Background Loop", "bg_loop")
    media("Lower Third", "lower_third", loop=False, clear_end=True)
    media("Socials Rotator", "socials_rotator")
    image("Socials Row", "socials_row")
    image("Webcam Frame (large)", "cam_frame_lg")
    image("Webcam Frame (small)", "cam_frame_sm")
    if "cam_frame_tall" in a:
        image("Webcam Frame (tall)", "cam_frame_tall")
    image("Chat Panel", "chat_panel")
    image("Latest Label", "label")
    image("Brand Tag", "brand_tag")
    S["Topic (edit me)"] = {"kind": "text", "text": b["text"].get("topic", "Today: edit this line"), "size": 40, "font": b.fonts["body"],
                            "color": b.palette["text"],
                            "outline": b.palette["outline"] if b["style"]["title"] == "bubble" else None}
    S["Webcam"] = {"kind": "webcam"}
    S["Game Capture"] = {"kind": "game"}
    S["Content (pick a window)"] = {"kind": "window"}
    S["Music (pick the app)"] = {"kind": "app_audio"}
    browser("Alert Box", "STREAMLABS_ALERTBOX", 800, 600, SL_ALERT_BOX, audio=True)
    browser("Media / Sound Alerts", "MEDIA_OR_SOUND_ALERTS", 1920, 1080, audio=True)
    browser("Chat Box", "CHAT_BOX", *chat_size(b), SL_CHAT_BOX)
    browser("Latest Events", "EVENT_LIST", 280, 48, SL_EVENT_LIST)
    browser("Viewer Count", "VIEWER_COUNT", 400, 60, SL_VIEWER_COUNT)
    browser("Sub Goal", "SUB_GOAL", *goal_size(b), SL_SUB_GOAL)
    browser("Tip Goal", "TIP_GOAL", 600, 72, SL_TIP_GOAL)
    browser("Bits Goal", "BITS_GOAL", 600, 72, SL_BITS_GOAL)
    browser("Now Playing", "NOW_PLAYING", 480, 80)
    if "bg_loop_v" in a:  # vertical canvas sources
        pages = a.get("screens_html", {}).get("pages", {})
        for name, kind in (("Starting Soon (bg V)", "starting"), ("Be Right Back (bg V)", "brb"), ("Ending (bg V)", "ending")):
            if kind + "_v" in pages:
                S[name] = {"kind": "html", "file": pages[kind + "_v"], "w": VW, "h": VH, "fallback": None}
            else:
                media(name, f"screen_{kind}_v")
        media("Background Loop (V)", "bg_loop_v")
        image("Socials Column", "socials_col")
    S["[S] Alerts"] = {"kind": "scene"}
    S["[S] Audio"] = {"kind": "scene"}
    # sources only a brand's layout overrides place (brand.json layout.scenes)
    if COUNTER in layout_refs(b):  # a goal / sign-up count typed by hand, lettered like the screen titles
        S[COUNTER] = {"kind": "text", "text": "Goal: 0/100", "size": 38, "font": b.fonts["heading"],
                      "color": b.palette["text"], "outline": b.palette["outline"]}
    if "sticker" in a:
        image("Sticker", "sticker")
    for name, size in b["layout"].get("sources", {}).items():  # native size of a widget, e.g. a round goal
        if name not in S or S[name]["kind"] != "browser":
            raise SystemExit(f"brand.json layout.sources: {name!r} is not a browser widget of the kit")
        S[name] = {**S[name], "w": size["w"], "h": size["h"]}
    return S

COUNTER = "Counter (edit me)"
FRAME_ASSET = {"Webcam Frame (large)": "cam_frame_lg", "Webcam Frame (small)": "cam_frame_sm",
               "Webcam Frame (tall)": "cam_frame_tall"}

def apply_overrides(b, a, scene_list, S):
    """brand.json layout.scenes, applied over the generated scenes: an entry moves/resizes an item already in the
    scene (null removes it); a source not in the scene is added under the shared [S] scenes. "frame" on a webcam
    puts that frame around it (replacing its old frame), sized for the camera when the asset was drawn for it."""
    ov = b["layout"].get("scenes", {})
    names = [n for n, _ in scene_list]
    for scene in ov:
        if scene not in names:
            raise SystemExit(f"brand.json layout.scenes: no scene {scene!r} (scenes: {', '.join(names)})")
    out = []
    for name, items in scene_list:
        items = [dict(it) for it in items]
        for src, spec in ov.get(name, {}).items():
            if src not in S:
                raise SystemExit(f"brand.json layout.scenes.{name}: no source {src!r}")
            hit = [it for it in items if it["source"] == src]
            if spec is None:
                items = [it for it in items if it["source"] != src]
                continue
            spec = dict(spec)
            frame = spec.pop("frame", None)
            if not hit:
                new = item(src)
                top = next((i for i, it in enumerate(items) if it["source"].startswith("[S] ")), len(items))
                items.insert(top, new); hit = [new]
            for it in hit:
                it.update(spec)
                if spec.get("fill"):
                    it["bounds"] = True
            if frame:
                if frame not in FRAME_ASSET or FRAME_ASSET[frame] not in a:
                    raise SystemExit(f"brand.json layout.scenes.{name}.{src}: frame {frame!r} not built for this brand")
                cam = hit[0]
                items = [it for it in items if it["source"] not in FRAME_ASSET]
                st = a[FRAME_ASSET[frame]].get("inset", 3)
                items.insert(items.index(cam) + 1, item(frame, cam["x"] - st, cam["y"] - st))
        out.append((name, items))
    return out

def item(source, x=0, y=0, w=None, h=None, visible=True, center=False, bounds=False, fill=False):
    """w/h: target size on canvas (scale is derived). bounds: fit the source inside w x h
    (for webcams and captures whose resolution we can't know). fill: cover w x h, cropping the
    overflow (a 16:9 webcam filling a portrait area)."""
    return {"source": source, "x": x, "y": y, "w": w, "h": h, "visible": visible, "center": center,
            "bounds": bounds or fill, "fill": fill}

def scenes(b, a):
    """Ordered list of (scene name, [items bottom -> top]). Nested scenes come last.
    brand.layout picks between variants: just_chatting framed|fullcam, chat panel|floating,
    chat_on_screens (chat over Starting / BRB / Ending, on the right)."""
    L = b["layout"]
    floating = L["chat"] == "floating"
    row_w, row_h = a["socials_row"]["w"], a["socials_row"]["h"]
    rot_w = a["socials_rotator"]["w"]
    # a sport title sits left of the on-screen chat: line the topic and socials up under it
    title_x = 650 if (b["style"]["title"] == "sport" and L["chat_on_screens"]) else W // 2
    comic = b["style"]["title"] == "comic"  # comic screens keep the bottom for their label: socials go on top
    if title_x != W // 2 and row_w > 1260:  # keep a long row left of the on-screen chat column
        k = 1260 / row_w; row_w, row_h = 1260, round(row_h * k)  # x 110: clear of corner decorations
        socials_row = item("Socials Row", 110, 990 - row_h // 2, row_w, row_h)
    elif comic:  # a slim strip along the top edge, above characters popping out of the screen's panel
        k = min(52 / row_h, 1200 / row_w); row_w, row_h = round(row_w * k), round(row_h * k)
        socials_row = item("Socials Row", (W - row_w) // 2, 4, row_w, row_h)
    else:
        if row_w > 1600:  # 7-8 socials with long handles: keep the row clear of the screen's corners
            k = 1600 / row_w; row_w, row_h = 1600, round(row_h * k)
            socials_row = item("Socials Row", max(48, title_x - row_w // 2), 990 - row_h // 2, row_w, row_h)
        else:
            socials_row = item("Socials Row", max(48, title_x - row_w // 2), 990 - row_h // 2)
    shared = [item("[S] Alerts"), item("[S] Audio")]

    def cam(x, y, iw, ih, frame):
        st = a["cam_frame_lg" if "large" in frame else "cam_frame_sm"].get("inset", 3)
        return [item("Webcam", x, y, iw, ih, bounds=True), item(frame, x - st, y - st)]

    def chat(x, y, w, h):
        """Chat area at x,y of w x h: a branded panel with the widget inside, or the widget alone."""
        if floating:
            cw_, ch_ = chat_size(b)
            return [item("Chat Box", x, y, w, w * ch_ / cw_)]
        k = w / 480
        return [item("Chat Panel", x, y, w, h), item("Chat Box", x + 16 * k, y + 84 * k, 448 * k, 620 * k)]

    screen_chat = chat(1340, 300, 440, 600) if L["chat_on_screens"] else []
    def screen(bg, extra=()):
        return [item(bg), *extra, *screen_chat, socials_row, *shared]

    goals = [item("Tip Goal", 40, 760, 600, 72), item("Sub Goal", 40, 840, 600, 72),
             item("Bits Goal", 40, 920, 600, 72, visible=False)]
    if L["just_chatting"] == "cozy":  # full cam, chat top-right, goals top-left, big handle bottom-centre
        tw, th = a["handle_tag"]["w"], a["handle_tag"]["h"]
        gw, gh = goal_size(b)
        just_chatting = [
            item("Webcam", 0, 0, W, H, fill=True),
            item("Chat Box", 1400, 392 - 520, 520, 520),  # bottom edge at y 392
            item("Sub Goal", 140, 152, gw, gh), item("Tip Goal", 140, 262, gw, gh, visible=False),
            item("Lower Third", 40, 640, visible=False),
            item("Socials Rotator", 24, H - 120, visible=False),
            item("Handle Tag", 1000 - tw // 2, 993 - round(th * 0.78)),
            *shared,
        ]
    elif L["just_chatting"] == "fullcam":
        just_chatting = [
            item("Webcam", 0, 0, W, H, bounds=True),
            *chat(1420, 260, 460, 720),
            *goals,
            item("Socials Rotator", 24, 24),
            item("Lower Third", 40, 560),
            *shared,
        ]
    else:
        just_chatting = [
            item("Background Loop"),
            item("Brand Tag", 64, 52),
            *cam(64, 150, 1280, 720, "Webcam Frame (large)"),
            *chat(1376, 150, 480, 720),
            item("Now Playing", 1376, 900, 480, 80),
            item("Sub Goal", 700, 950, 600, 72, visible=False),
            item("Socials Rotator", 56, 930),
            item("Lower Third", 84, 690),
            *shared,
        ]
    top_cam = L["gameplay_cam"] == "top_right"  # cam in the top-right corner, socials under it
    def tall_cam_over(capture):
        """Portrait cam top-left over a full-screen capture, goal under the cam, small chat top-right."""
        st = a["cam_frame_tall"].get("inset", 3)
        gw, gh = goal_size(b); cw_, ch_ = chat_size(b)
        return [
            item(capture, 0, 0, W, H, bounds=True),
            item("Webcam", 82, 34, 288, 384, fill=True), item("Webcam Frame (tall)", 82 - st, 34 - st),
            item("Sub Goal", 60, 432, gw * 0.7, gh * 0.7),
            item("Chat Box", 1652, 282 - 265 * ch_ / cw_, 265, 265 * ch_ / cw_),  # bottom edge at y 282
            item("Socials Rotator", 24, 520, visible=False),
            item("Latest Label", 32, 984, visible=False), item("Latest Events", 32 + 128, 988, 280, 48, visible=False),
            item("Viewer Count", 1496, 1000, 400, 60, visible=False),
            *shared,
        ]
    if L["gameplay_cam"] == "top_left":
        gameplay = tall_cam_over("Game Capture")
    else:
        gameplay = [
            item("Game Capture", 0, 0, W, H, bounds=True),
            item("Latest Label", 32, 740 if not top_cam else 984),
            item("Latest Events", 32 + 128, 744 if not top_cam else 988, 280, 48),
            *(cam(32, 812, 384, 216, "Webcam Frame (small)") if not top_cam else
              cam(W - 32 - 384, 32, 384, 216, "Webcam Frame (small)")),
            item("Socials Rotator", W - 24 - rot_w, 24 if not top_cam else 300),
            item("Chat Box", 1450, 300 if not top_cam else 400, 448, 620, visible=False),
            item("Viewer Count", 1496, 1000, 400, 60, visible=False),
            *shared,
        ]
    react = tall_cam_over("Content (pick a window)") if L["gameplay_cam"] == "top_left" else [
        item("Background Loop"),
        item("Content (pick a window)", 32, 32, 1440, 810, bounds=True),
        *cam(1504, 40, 384, 216, "Webcam Frame (small)"),
        *chat(1504, 300, 384, 576),
        item("Viewer Count", 32, 880, 400, 60),
        item("Socials Rotator", 24, 960),
        item("Brand Tag", 1504, 980),
        *shared,
    ]
    topic_y = 880 if b["style"]["title"] in ("bubble", "sport") else 800
    if b["style"]["title"] == "sport" and b.get("avatar_path") and "starting" in b["avatar_screens"] and L["chat_on_screens"]:
        topic_y = 905  # the avatar pushes the title down
    if comic:  # bottom-left, clear of the screen's own label in the bottom-right corner
        title_x, topic_y = 560, 1000
    return apply_overrides(b, a, [
        ("Starting Soon", screen("Starting Soon (bg)", [item("Topic (edit me)", title_x, topic_y, center=True)] if b["text"].get("topic", "x") else [])),
        ("Just Chatting", just_chatting),
        ("Gameplay", gameplay),
        ("React", react),
        ("Be Right Back", screen("Be Right Back (bg)")),
        ("Ending", screen("Ending (bg)")),
        ("[S] Alerts", [item("Media / Sound Alerts", 0, 0, W, H), item("Alert Box", (W - 800) // 2, 40, 800, 600)]),
        ("[S] Audio", [item("Music (pick the app)")]),
    ], sources(b, a))

FIRST_SCENE = "Starting Soon"

# ---------------------------------------------------------------- vertical canvas
VW, VH = 1080, 1920
VERTICAL_CANVAS = "Aitum Vertical"   # the Aitum Vertical plugin finds its canvas by this name
V = " (V)"                           # vertical scene names: "Gameplay (V)" ...

def vertical_scenes(b, a):
    """1080x1920 scenes for the vertical canvas, same sources as horizontal (one webcam, one alert box).
    Proportions follow the reference: full-height cam for chatting, cam over game for gameplay,
    stacked socials on the screens; labels, goals and viewer counts stay horizontal-only."""
    if "bg_loop_v" not in a:
        return []
    cw, chh = a["socials_col"]["w"], a["socials_col"]["h"]
    socials = item("Socials Column", (VW - cw) // 2, VH - chh - 150)
    html_v = "starting_v" in a.get("screens_html", {}).get("pages", {})
    topic_vy = min(1290, VH - chh - 150 - 70)
    if html_v:  # the page's label sits 200 px above the bottom edge
        rw, rh = a["socials_row"]["w"], a["socials_row"]["h"]
        k = min(1000 / rw, 48 / rh); rw, rh = round(rw * k), round(rh * k)
        socials = item("Socials Row", (VW - rw) // 2, VH - rh - 36, rw, rh)
        topic_vy = VH - rh - 36 - 52
    alerts = [item("Media / Sound Alerts", 0, 420, VW, 608), item("Alert Box", 90, 300, 900, 675),
              item("Music (pick the app)")]
    def screen(bg, extra=()):
        return [item(bg), *extra, socials, *alerts]
    def framed_cam(x, y, iw, frame_key, frame):
        """Webcam iw wide (16:9) with the brand frame scaled to match."""
        f = a[frame_key]; inner = f["w"] - 2 * f.get("inset", 3)
        k = iw / inner; ih = iw * 9 / 16
        return [item("Webcam", x, y, iw, ih, bounds=True),
                item(frame, x - f.get("inset", 3) * k, y - f.get("inset", 3) * k, f["w"] * k, f["h"] * k)]
    chat_w = 470
    return [
        ("Starting Soon" + V, screen("Starting Soon (bg V)", [  # topic line sits above the socials column
            item("Topic (edit me)", VW // 2, topic_vy, center=True)] if b["text"].get("topic", "x") else [])),
        ("Just Chatting" + V, [
            item("Webcam", 0, 0, VW, VH, fill=True),
            item("Chat Box", 40, 1180, chat_w, chat_w * chat_size(b)[1] / chat_size(b)[0]),
            item("Socials Rotator", 40, 80),
            item("Lower Third", 40, 1000),
            *alerts]),
        ("Gameplay" + V, [
            item("Webcam", 0, 0, VW, 760, fill=True),
            item("Game Capture", 0, 760, VW, VH - 760, fill=True),
            item("Socials Rotator", 40, 712),
            *alerts]),
        ("React" + V, [
            item("Background Loop (V)"),
            item("Content (pick a window)", 0, 160, VW, 608, bounds=True),
            *framed_cam(60, 860, 960, "cam_frame_lg", "Webcam Frame (large)"),
            item("Brand Tag", 60, 1490),
            item("Socials Rotator", 52, 1590),
            *alerts] if b["layout"]["vertical_react"] == "content_top" else [
            # cam on top, content below, handle on the seam (the short-form reaction format)
            item("Background Loop (V)"),
            item("Webcam", 0, 0, VW, 860, fill=True),
            item("Content (pick a window)", 0, 960, VW, 608, bounds=True),
            item("Socials Rotator", 40, 870),
            item("Brand Tag", 40, 1600),
            *alerts]),
        ("Be Right Back" + V, screen("Be Right Back (bg V)")),
        ("Ending" + V, screen("Ending (bg V)")),
    ]
