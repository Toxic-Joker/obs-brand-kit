"""kit/tracks.py: 1 stream, 2 VOD (no music), 3 voice, 4 game/content, 5 music, 6 alerts + sound effects."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import tracks  # noqa: E402
from kit.tracks import CONTENT, FX, MUSIC, VOICE  # noqa: E402

def src(name, sid, mixers=255, **settings):
    return {"name": name, "id": sid, "mixers": mixers, "settings": settings}

class Tracks(unittest.TestCase):
    def test_roles(self):
        cases = [(src("Mic", "wasapi_input_capture"), VOICE),
                 (src("x", "wasapi_process_output_capture", window="Song:Chrome_WidgetWin_1:Spotify.exe"), MUSIC),
                 (src("Music (pick the app)", "wasapi_process_output_capture"), MUSIC),
                 (src("x", "wasapi_process_output_capture", window="VoicemodV3:Qt:Voicemod.exe"), FX),
                 (src("x", "wasapi_process_output_capture", window="Game:Unreal:game.exe"), CONTENT),
                 (src("Capture Card", "dshow_input"), CONTENT),
                 (src("Cam", "dshow_input", video_device_id="HD Pro Webcam C920:x"), VOICE),
                 (src("chrome", "window_capture"), CONTENT),
                 (src("Desktop Audio", "wasapi_output_capture"), CONTENT),
                 (src("Alerts", "browser_source"), FX),
                 (src("Stinger", "ffmpeg_source"), FX)]
        for s, want in cases:
            self.assertTrue(tracks.route(s), s["name"])
            self.assertEqual(s["mixers"], want, s["name"])

    def test_vod_has_no_music_and_stream_has_all(self):
        self.assertFalse(MUSIC & 2)
        for m in (VOICE, CONTENT, MUSIC, FX):
            self.assertTrue(m & 1)
        self.assertEqual(VOICE | CONTENT | MUSIC | FX, 63)

    def test_already_split_and_silent_sources_stay(self):
        custom = src("Mic", "wasapi_input_capture", mixers=1 | 2 | 4 | 8)
        silent = src("Logo", "image_source")
        self.assertFalse(tracks.route(custom)); self.assertEqual(custom["mixers"], 15)
        self.assertFalse(tracks.route(silent))

    def test_leaks(self):
        coll = {"sources": [src("Mic", "wasapi_input_capture"), src("Logo", "image_source"),
                            src("Spotify", "wasapi_process_output_capture", mixers=MUSIC)],
                "AuxAudioDevice1": src("Mic/Aux", "wasapi_input_capture")}
        self.assertEqual(tracks.leaks(coll), ["Mic", "Mic/Aux"])

if __name__ == "__main__":
    unittest.main()
