"""Real signal regression: ducking, limiter, exact duration, disable and cache."""
import array
import math
from pathlib import Path
import shutil
import tempfile
import unittest
import wave

from tools.audio_master import prepare_audio, select_music, TRACKS


def write_signal(path, seconds, frequency, gated=False):
    rate = 48000
    samples = array.array("h", (int(10000 * math.sin(2 * math.pi * frequency * i / rate))
                               if not gated or 2 <= i / rate < 5 or 7 <= i / rate < 9 else 0
                               for i in range(int(seconds * rate))))
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes(samples.tobytes())


def read_signal(path):
    with wave.open(str(path), "rb") as source:
        params = source.getparams()
        samples = array.array("h", source.readframes(params.nframes))
    return params, samples[::params.nchannels]


def tone_amplitude(samples, frequency, start, end, rate=48000):
    indexes = range(int(start * rate), int(end * rate))
    re = sum(samples[i] * math.cos(2 * math.pi * frequency * i / rate) for i in indexes)
    im = sum(samples[i] * math.sin(2 * math.pi * frequency * i / rate) for i in indexes)
    return 2 * math.hypot(re, im) / len(indexes)


class SelectionTests(unittest.TestCase):
    def test_explicit_disable_mood_and_determinism(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for track in TRACKS:
                (root / track).touch()
            self.assertIsNone(select_music({"music": False}, root))
            self.assertEqual(select_music({"music": "music/dark_investigative.wav"}, root).name, TRACKS[2])
            self.assertEqual(select_music({"musicMood": "coding"}, root).name, TRACKS[0])
            self.assertEqual(select_music({"title": "test"}, root), select_music({"title": "test"}, root))
            with self.assertRaises(ValueError):
                select_music({"music": "../../secret.wav"}, root)


class MasteringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from pipeline import FFMPEG
        cls.ffmpeg = Path(FFMPEG)
        if not cls.ffmpeg.is_file() and not shutil.which(str(cls.ffmpeg)):
            raise unittest.SkipTest("FFmpeg unavailable")

    def test_master_ducks_music_and_cache_tracks_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            music = root / "music"
            music.mkdir()
            write_signal(root / "narration.wav", 10, 1000, gated=True)
            write_signal(music / TRACKS[0], 2, 220)
            brief = {"music": TRACKS[0], "musicVolume": 0.5}
            result = prepare_audio(root, brief, self.ffmpeg, music)
            params, samples = read_signal(result["path"])
            self.assertEqual((params.framerate, params.nchannels, params.nframes), (48000, 2, 480000))
            self.assertLessEqual(max(abs(s) for s in samples), 27600)
            self.assertEqual(result["report"]["music_volume"], 0.12)
            self.assertTrue(result["report"]["loudnorm"])
            speech_bed = tone_amplitude(samples, 220, 3.5, 4.0)
            pause_bed = tone_amplitude(samples, 220, 6.2, 6.7)
            self.assertLess(speech_bed, pause_bed * 0.65, (speech_bed, pause_bed))
            self.assertTrue(prepare_audio(root, brief, self.ffmpeg, music)["cached"])
            # A changed input must invalidate even when filename is identical.
            write_signal(music / TRACKS[0], 2, 330)
            self.assertFalse(prepare_audio(root, brief, self.ffmpeg, music)["cached"])
            # A damaged output must not satisfy the cache.
            result["path"].write_bytes(b"broken")
            self.assertFalse(prepare_audio(root, brief, self.ffmpeg, music)["cached"])
            disabled = prepare_audio(root, {"music": False}, self.ffmpeg, music)
            self.assertIsNone(disabled["music"])
            self.assertFalse(disabled["report"]["ducking"])
            _, no_music = read_signal(disabled["path"])
            self.assertLess(tone_amplitude(no_music, 220, 6.2, 6.7), 2)


if __name__ == "__main__":
    unittest.main()
