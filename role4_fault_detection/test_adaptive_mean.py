import unittest

import numpy as np

from .detector import AdaptiveMeanDetector


class AdaptiveMeanTests(unittest.TestCase):
    def test_matches_window_definition_through_noise_change_and_bias(self):
        rng = np.random.default_rng(42)
        samples = np.r_[rng.normal(0, 0.3, 500), rng.normal(0, 1, 500), np.full(500, -1)]
        differences = np.diff(samples, prepend=samples[0])
        detector = AdaptiveMeanDetector()
        for end, residual in enumerate(samples, start=1):
            noise = max(
                np.sqrt(np.mean(differences[max(0, end - size):end] ** 2) / 2)
                for size in (20, 200, 400)
            )
            threshold = detector.multiplier * max(0.1, noise)
            expected = end >= 200 and abs(np.mean(samples[end-200:end])) > threshold
            self.assertEqual(detector.update(residual, 0.1), expected)
            self.assertAlmostEqual(detector.threshold, threshold)

    def test_reset_restarts_warmup_and_accepts_new_step(self):
        detector = AdaptiveMeanDetector()
        for dt, count in [(0.1, 200), (0.2, 100)]:
            for _ in range(count - 1):
                self.assertFalse(detector.update(-1, dt))
            self.assertTrue(detector.update(-1, dt))
            detector.reset()
