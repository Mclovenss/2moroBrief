"""A capture cannot reappear anywhere in a video, including its endpoints."""
import unittest

import pipeline


class ScreenshotOccurrenceTests(unittest.TestCase):
    @staticmethod
    def shot(capture, bottom=None):
        result = {'capture_id': capture, 'type': 'evidence'}
        if bottom is not None:
            result.update(type='split', splitBottomCaptureId=bottom)
        return result

    def test_distinct_shots_and_split_panels_pass(self):
        pipeline._assert_no_duplicate_captures([
            self.shot('opening'), self.shot('left', 'right'), self.shot('closing')])

    def test_opening_cannot_return_at_end(self):
        for shots in ([self.shot('a'), self.shot('a')],
                      [self.shot('a'), self.shot('b'), self.shot('a')]):
            with self.subTest(shots=shots), self.assertRaises(pipeline.StageError):
                pipeline._assert_no_duplicate_captures(shots)

    def test_endpoint_reuse_cannot_hide_middle_reuse(self):
        with self.assertRaises(pipeline.StageError):
            pipeline._assert_no_duplicate_captures([
                self.shot('a'), self.shot('a'), self.shot('b'), self.shot('a')])

    def test_single_split_cannot_repeat_same_image(self):
        with self.assertRaises(pipeline.StageError):
            pipeline._assert_no_duplicate_captures([self.shot('a', 'a')])

    def test_split_panel_cannot_repeat_across_shots(self):
        for shots in ([self.shot('a', 'b'), self.shot('b')],
                      [self.shot('a'), self.shot('b', 'a')],
                      [self.shot('a', 'b'), self.shot('c', 'b')]):
            with self.subTest(shots=shots), self.assertRaises(pipeline.StageError):
                pipeline._assert_no_duplicate_captures(shots)

    def test_crop_zoom_and_label_do_not_create_new_capture(self):
        first = dict(self.shot('a'), bbox=[0, 0, 400, 300], sourceLabel='Opening')
        second = dict(self.shot('a'), bbox=[100, 100, 600, 400], sourceLabel='Closing',
                      camera={'move': 'push-in'})
        with self.assertRaises(pipeline.StageError):
            pipeline._assert_no_duplicate_captures([first, second])


if __name__ == '__main__':
    unittest.main()
