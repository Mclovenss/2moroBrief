import unittest
import pipeline

class SentenceShotTimingTests(unittest.TestCase):
    def test_measured_durations_include_pause_and_preserve_total(self):
        shots=[{'duration':10},{'duration':10}]
        metrics={'pause_ms':450,'chunks':[{'text':'First sentence.','audio_seconds':2.2},{'text':'Second sentence.','audio_seconds':3.1}]}
        pipeline.apply_sentence_timing(shots,metrics)
        self.assertAlmostEqual(shots[0]['duration'],2.65)
        self.assertAlmostEqual(sum(s['duration'] for s in shots),5.75)
        self.assertEqual(sum(pipeline.compute_frame_boundaries([s['duration'] for s in shots],30,5.75)),173)
    def test_mismatch_or_camera_beyond_generated_speech_fails(self):
        metrics={'chunks':[{'text':'Short sentence.','audio_seconds':1}]}
        with self.assertRaises(pipeline.StageError):
            pipeline.apply_sentence_timing([{},{}],metrics)
        with self.assertRaises(pipeline.StageError):
            pipeline.apply_sentence_timing([{'camera':{'end':2}}],metrics)

