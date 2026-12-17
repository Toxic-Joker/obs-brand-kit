"""Audio tracks (OBS: Edit > Advanced Audio Properties > Tracks), the same in every collection.

1 = stream (everything), 2 = VOD / YouTube (everything but music: no DMCA on the replay),
3-6 = one isolated stem each, so a recording can be remixed in the editor:
3 voice, 4 game / content, 5 music, 6 alerts and sound effects.
A recording only keeps them apart if Settings > Output > Recording has all six tracks ticked.
"""
VOICE = 1 | 2 | 4
CONTENT = 1 | 2 | 8
MUSIC = 1 | 16
FX = 1 | 2 | 32
STEMS = 4 | 8 | 16 | 32  # tracks 3-6

MUSIC_APPS = ("spotify", "music", "deezer", "tidal", "itunes", "foobar", "vlc.exe", "winamp", "aimp")
FX_APPS = ("voicemod", "soundpad", "sound effect", "sfx", "soundboard")
CONTENT_DEVICES = ("capture", "game", "console", "elgato", "hdmi", "usb2 video")


def role(sid, name, settings):
    """Mixer bitmask for an audio source, from its type and what it captures; None = not audio."""
    what = f"{name} {settings.get('window', '')} {settings.get('video_device_id', '')}".lower()
    if sid in ("wasapi_input_capture", "coreaudio_input_capture", "pulse_input_capture"):
        return VOICE
    if sid == "wasapi_process_output_capture":
        if any(a in what for a in MUSIC_APPS): return MUSIC
        if any(a in what for a in FX_APPS): return FX
        return CONTENT
    if sid == "dshow_input":  # capture cards carry the game; a webcam's own mic is voice
        return CONTENT if any(d in what for d in CONTENT_DEVICES) else VOICE
    if sid in ("wasapi_output_capture", "game_capture", "window_capture"):
        return CONTENT
    if sid in ("browser_source", "ffmpeg_source", "vlc_source"):  # alerts, sound alerts, stingers, clips
        return FX
    return None


def route(src):
    """Give a source on every stem track (OBS's default, 255) its role's tracks. Sources already split
    (copied from a collection the streamer set up) and sources without audio are left as they are."""
    m = src.get("mixers", 255)
    if m & STEMS != STEMS: return False
    r = role(src["id"], src.get("name", ""), src.get("settings", {}))
    if r is None or r == m: return False
    src["mixers"] = r
    return True


def leaks(collection):
    """Names of audio sources still on every stem track (they would bleed into each isolated stem)."""
    srcs = list(collection.get("sources", [])) + [v for k, v in collection.items()
                                                  if k.startswith(("DesktopAudioDevice", "AuxAudioDevice"))]
    return [s["name"] for s in srcs
            if s.get("mixers", 0) & STEMS == STEMS and role(s["id"], s.get("name", ""), s.get("settings", {}))]
