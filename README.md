<h1 align="center">OBS Brand Kit</h1>

<p align="center">
  <b>One <code>brand.json</code> in, a complete animated stream package out.</b><br>
  Scene collection for OBS · <code>.overlay</code> for Streamlabs · no paid packs, no leaked keys.
</p>

<p align="center">
  <img src="docs/images/hero.png" alt="The same generator producing two different brands: a pastel cloud style and a dark minimal style" width="100%">
</p>

<p align="center">
  <i>Same code, two <code>brand.json</code> files. Every image on this page is real build output.</i>
</p>

---

## What you get

<table>
  <tr>
    <td width="50%" align="center"><img src="docs/images/screens_cloudberry.gif" alt="Cloudberry Starting, BRB and Ending loops"><br><sub><b>Starting · BRB · Ending</b> loops (Cloudberry)</sub></td>
    <td width="50%" align="center"><img src="docs/images/screens_northwind.gif" alt="Northwind Starting, BRB and Ending loops"><br><sub><b>Starting · BRB · Ending</b> loops (Northwind)</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/stinger_cloudberry.gif" alt="Cloud stinger transition"><br><sub><b>Stinger:</b> clouds roll in, the scene switches while covered, clouds roll off</sub></td>
    <td align="center"><img src="docs/images/stinger_northwind.gif" alt="Panel wipe stinger transition"><br><sub><b>Stinger:</b> two-panel wipe with the logo</sub></td>
  </tr>
</table>

### Every scene a streamer needs

Rendered by OBS itself after importing the kit. Webcam and game areas are black until you pick your devices.

<img src="docs/images/scenes_cloudberry.png" alt="Cloudberry scenes in OBS: Starting Soon, Just Chatting, Gameplay, React, Be Right Back, Ending" width="100%">

<details>
<summary><b>Same scenes, Northwind style</b></summary>
<br>
<img src="docs/images/scenes_northwind.png" alt="Northwind scenes in OBS" width="100%">
</details>

### Vertical too (TikTok, Shorts, Reels)

Every scene also comes in **1080×1920**, on the canvas the
[Aitum Vertical](https://github.com/Aitum/obs-vertical-canvas) plugin uses. If the streamer has the
plugin, the vertical scenes show up in its dock and **follow the horizontal ones** (switch to Gameplay,
vertical switches to Gameplay (V)). If they don't, nothing changes: the vertical scenes stay hidden.
Webcam, alert box and music are shared with horizontal, so they're set up once. The vertical scenes
use the brand's portrait stinger: double-click `Add vertical stinger.cmd` in the kit once (OBS closed)
to add it to the plugin's transition list.

<img src="docs/images/vertical_cloudberry.png" alt="The six vertical scenes: Starting Soon, Just Chatting, Gameplay, React, Be Right Back, Ending" width="100%">

<sub>Rendered by OBS on the Aitum Vertical canvas. Just Chatting and Gameplay show the layout with labelled
stand-ins where your webcam and game go (dashed boxes are the widget slots).</sub>

<details>
<summary><b>Northwind vertical</b></summary>
<br>
<img src="docs/images/vertical_northwind.png" alt="The vertical scenes in Northwind style" width="100%">
</details>

### The parts

<img src="docs/images/parts_cloudberry.png" alt="Webcam frame, lower third, socials rotator, socials row and brand tag in Cloudberry style" width="100%">

<details>
<summary><b>Northwind parts</b></summary>
<br>
<img src="docs/images/parts_northwind.png" alt="The same parts in Northwind style" width="100%">
</details>

| Asset | Format | Where it's used |
|---|---|---|
| 🎬 Starting / BRB / Ending screens | seamless loop, WebM | full-screen scenes |
| 🌌 Background loop | WebM | Just Chatting, React |
| ✨ Stinger | WebM with transparency + soft whoosh | every scene change |
| 🏷️ Lower third (name + tagline) | WebM with transparency, plays once | Just Chatting |
| 🔁 Socials rotator | WebM with transparency | Just Chatting, Gameplay, React |
| 🖼️ Webcam frames, socials row, chat panel, "Latest" pill, brand tag | PNG | all over |
| 🔔 Alert box, chat, goals, events, viewer count, now playing | placeholder browser sources | paste your own links |

---

## How it works

```mermaid
flowchart LR
    B["brands/&lt;name&gt;/brand.json<br/>colours · fonts · logo · socials · style"] --> G["python -m kit build"]
    G --> E["EffectCraft renders<br/>screens · stinger · frames"]
    G --> L["one scene layout"]
    E --> O["OBS scene collection<br/>(.json + assets, zipped)"]
    L --> O
    E --> S["Streamlabs .overlay"]
    L --> S
    O --> C{"safety checks"}
    S --> C
    C -->|OK| H["hand over to the streamer"]
```

## Make a kit in 3 steps

**1. Describe the brand.** Copy a sample (`brands/northwind` or `brands/cloudberry`) to
`brands/<their-name>/` and edit `brand.json`:

```jsonc
{
  "name": "Cloudberry",
  "handle": "cloudberrylive",
  "tagline": "cozy chats & silly games",
  "palette": { "bg": "#A9C6F6", "bg2": "#E7A8E6", "primary": "#E46FD0", "outline": "#B8179C", ... },
  "fonts":   { "heading": "Sniglet", "heading_style": "ExtraBold", "body": "Inter" },
  "logo": "logo.svg",
  "socials": [ { "platform": "twitch", "handle": "cloudberrylive" }, ... ],
  "style":   { "background": "sky", "title": "bubble", "frame_glow": true, "motion": "lively" },
  "layout":  { "just_chatting": "fullcam", "chat": "floating", "chat_on_screens": true },
  "transition": { "style": "clouds" },
  "text":    { "starting_kicker": "The stream will be", "starting": "Starting soon", ... }
}
```

**2. Build** (about 2 minutes):

```bash
python -m kit build brands/<their-name>
```

**3. Hand over** `dist/<Name> Brand Kit (OBS).zip` and/or `dist/<Name> Brand Kit.overlay`.
The zip contains `IMPORT.md`, a step-by-step guide for the streamer.

> 💡 Changed only text or layout? Add `--skip-render`. Re-render a single piece with `--only lower_third,stinger`.

## Pick a look

| Option | Choices | What it does |
|---|---|---|
| `style.background` | `glow` · `sky` · `pitch` · `halftone` · `track` | dark with two soft drifting glows, a pastel gradient with clouds and twinkling sparkles (`palette.bg` → `palette.bg2`), match night: dark green gradient, floodlight streaks, triangle grids and corner slashes, or comic: dark gradient with drifting halftone dots in `palette.primary` in two corners, or race broadcast: `palette.bg` → `palette.bg2` with thin diagonal light lines (every third in `palette.primary`) gliding in and out, slanted primary bands in two corners and a small chequered-flag square |
| `style.title` | `clean` · `bubble` · `sport` · `comic` | crisp heading, big rounded outlined titles in `palette.outline`, or heavy italic two-tone titles (last word in `palette.primary`) over a slashed rule, on the left when chat shows on the screens, or comic lettering (white, `palette.outline` stroke, hard `palette.primary` shadow) under a tilted panel holding the logo; socials move to the top of the screens |
| `style.frame` | `round` · `angular` · `panel` | rounded panels, cut corners with a primary edge (bracketed webcam frames with a slanted `/// HANDLE` plate, a chat panel with a `CHAT` tab), or comic panels: square white webcam border with a hard primary offset shadow and a `@HANDLE` caption box |
| `style.social_labels` | `false` · `true` | put the platform name (`YouTube :`) over each handle in the socials row, with dividers |
| `style.frame_glow` | `true` · `false` | soft glow and a light rim around webcam frames |
| `style.radius` / `style.stroke` | numbers | corner roundness and frame thickness |
| `style.motion` | `calm` · `lively` | 12 s or 8 s loops, slower or quicker socials |
| `style.screen_logo` | `true` · `false` | logo above the screen titles |
| `layout.just_chatting` | `framed` · `fullcam` · `cozy` | webcam beside the chat, filling the screen with goals on the side, or cozy: full webcam, a square chat widget loose in the top-right corner (placed by its bottom edge, older lines run off the top), sub goal top-left, a big lettered `@HANDLE` near the bottom; lower third and socials rotator ship hidden |
| `layout.chat` | `panel` · `floating` | chat inside a branded panel, or bubbles straight on the scene |
| `layout.chat_on_screens` | `true` · `false` | show chat on Starting / BRB / Ending |
| `avatar` / `avatar_screens` | a transparent `.png` · list of screens (default `["starting"]`) | with `style.title: sport` and chat on the screens: the avatar top-left, fading into the title |
| `layout.gameplay_cam` | `bottom_left` · `top_right` · `top_left` | where the webcam sits over the game (socials rotator goes under a top-right cam; `top_left`: a 288×384 portrait cam top-left in a `Webcam Frame (tall)`, the sub goal as a line under it, a small chat top-right; React uses the same layout over the window capture) |
| `layout.scenes` | `{"<scene>": {"<source>": {"x", "y", "w", "h", "visible", "fill", "bounds", "frame"} \| null}}` | exact placements measured from a reference, applied over the generated layout (canvas px). An entry moves or resizes a source already in that scene, `null` removes it, a source not in the scene is added under the alerts. `"frame": "Webcam Frame (tall)"` on the `Webcam` draws that frame for exactly its `w`×`h` and puts it around it. Two sources exist only for this: `Counter (edit me)` (a hand-typed goal line in the title font) and `Sticker` (the logo drawn to fit its `w`×`h`). See `brands/cloudberry` |
| `layout.sources` | `{"<widget>": {"w": 200, "h": 135}}` | native size of a browser widget (a round goal instead of a bar, a chat of another shape), so placing it doesn't stretch it |
| `screens` | `{"html": "../my-screens/index.html"}` (+ optional `modes`, `vertical`) | use your own HTML page for Starting / BRB / Ending in OBS. The page and the files it references are bundled into the kit, following linked pages, scripts and styles (a router page that opens `start.html` / `end.html` brings their files along; baked copies whose name clashes with a linked page get a `screen_` prefix); Google Fonts links are replaced by the brand's font files. It must read its mode as `params.get('mode') \|\| 'start'`: one copy per screen is written with `modes` (default `start` · `break` · `end`) as its default, because OBS's Local file box can't take `?mode=`. Streamlabs uses the rendered screens. With `"vertical": {"layout": "vertical"}` the `(V)` scenes get portrait copies with those page parameters baked in too (`start_v.html` …), and the rendered vertical screens are skipped; otherwise they use the rendered ones |
| `transition` | `{"style": "panels"}` · `{"style": "clouds"}` · `{"style": "slash"}` · `{"file": "x.webm", "point_ms": 800}` | wipe, cloud roll-in, slanted bands sweeping across, or your own transparent stinger |
| `text.*_kicker` / `text.*_sub` | text, or `""` | small line above / below each title (empty hides it) |
| `text.topic` | text, or `""` | the live-editable topic line on Starting Soon (default `Today: edit this line`; `""` leaves it out, e.g. when the screen page has its own) |
| `vertical` | `true` (default) · `false` | add the 1080×1920 scenes for Aitum Vertical (portrait screens, stinger and socials column are rendered too) |

Other fields: `palette` (`bg`, `surface`, `primary`, `accent`, `text`, `muted`, optional `bg2`,
`outline`, `cloud`), `fonts` (any installed font; list free font files in `fonts.files` to ship
them), `logo` (`.svg` or `.png`, or leave it out for a monogram), and up to 7 `socials` (a platform may appear twice, e.g. two TikTok accounts) from
`twitch, youtube, x, instagram, tiktok, snapchat`.

## Importing (for the streamer)

| | OBS Studio | Streamlabs Desktop |
|---|---|---|
| File | `<Name> Brand Kit.json` in the unzipped folder | `<Name> Brand Kit.overlay` |
| Menu | Scene Collection ▸ **Import** | Settings ▸ Scene Collections ▸ **Import Overlay File** |
| Widgets | paste your own links into the `PASTE_YOUR_…` sources | linked to your Streamlabs account automatically |
| Your other collections | untouched | untouched |
| Vertical scenes | automatic with Aitum Vertical (OBS 31+); on OBS 30 or older import `… (horizontal only).json` | horizontal only |

## 🔒 Safety

- **Nothing private ships.** Widget sources are `about:blank#PASTE_YOUR_…_URL`: transparent until the
  streamer pastes their own link. `.overlay` widgets are blank.
- **The build refuses to finish** if it finds a web URL, a token-like string, a local path or a missing file.
- **Tests** (`python -m unittest discover -s tests`) also check the output against every key and handle
  in the reference collection on this PC (read at test time, never stored).
- **Portable:** every file path is relative (`./assets/...`), so the kit works on any PC.

## Connect the tools you already use (optional)

Already streaming with another collection? The connect tools build a **personal** copy of your kit wired
to the alert box, chat, now-playing, sound alerts, camera, capture card and mics that collection really
uses, and leave out everything it doesn't:

```bash
python -I tools/obs_inventory.py list
python -I tools/obs_inventory.py tools "<your collection>"
python -I tools/obs_connect.py <your folder>/plan.json
python tools/obs_connect_check.py "<new collection>" --out <folder>
```

Your links and tokens go straight into the new collection in OBS, never into this repo, and your old
collection is only read. Guide and plan format: [`docs/CONNECT.md`](docs/CONNECT.md).

## Testing in OBS

```bash
python tools/verify_obs.py "dist/<slug>/<Name> Brand Kit.json" --out <folder>
```

Close OBS first. The script loads the kit as a new collection `<Name> Brand Kit (test import)`,
checks every file, screenshots every scene, then puts OBS back on your previous collection.
It never overwrites a collection. Remove the test collection in OBS when you're done.

README images: `python tools/readme_images.py --obs-shots <slug>=<verify_obs output folder> ...`
(needs Pillow and ffmpeg).

---

<sub>Docs: <a href="docs/PRD.md">PRD</a> · <a href="docs/ARCHITECTURE.md">Architecture</a> (formats, decisions) · <a href="docs/ARCHITECTURE-ESSENTIALS.md">Essentials</a>. Icons: <a href="https://simpleicons.org">Simple Icons</a> (CC0). Sample font: Sniglet (SIL OFL).</sub>
