import unittest
import numpy as np
from evaluate import aligned_rmsd, evaluate, passes, synthetic_data


class EvaluationTests(unittest.TestCase):
    def test_strict_thresholds(self):
        good = dict(ipae=6, complex_plddt=.95, scrmsd=1)
        self.assertTrue(passes(good))
        for key, boundary in [("ipae", 7), ("complex_plddt", .9), ("scrmsd", 1.5)]:
            self.assertFalse(passes(dict(good, **{key: boundary})))
        with self.assertRaises(ValueError):
            passes(dict(good, complex_plddt=95))
        with self.assertRaises(ValueError):
            passes(dict(good, ipae=float("nan")))

    def test_rigid_motion_and_reflection(self):
        points = np.random.default_rng(1).normal(size=(12, 3))
        rotation = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]])
        self.assertAlmostEqual(aligned_rmsd(points, points @ rotation + 10), 0)
        self.assertGreater(aligned_rmsd(points, points * [-1, 1, 1]), .1)
        self.assertEqual(aligned_rmsd(points, points[:5]), float("inf"))

    def test_end_to_end_and_same_sequence(self):
        result = evaluate(synthetic_data())
        a = [r for r in result if r["method"] == "Synthetic-A"]
        b = [r for r in result if r["method"] == "Synthetic-B"]
        self.assertEqual([r["unique_successes"] for r in a], [0, 0, 1, 1, 2, 2, 3])
        self.assertEqual(a[-1]["cumulative_gpu_hours"], 7)
        self.assertEqual(b[-1]["cumulative_gpu_hours"], 10.5)
        self.assertEqual(b[-1]["unique_successes"], 2)
        self.assertEqual(a[-1]["successful_sequences"], 4)

    def test_duplicate_and_cost_validation(self):
        rows = synthetic_data()
        with self.assertRaises(ValueError):
            evaluate(rows + [rows[0]])
        rows[0]["gpu_hours"] = -1
        with self.assertRaises(ValueError):
            evaluate(rows)


if __name__ == "__main__":
    unittest.main()
