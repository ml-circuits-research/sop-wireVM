import unittest
from panel_steps import progress


class TestProgress(unittest.TestCase):
    def test_recovery_does_not_erase_first_failure(self):
        score = progress([[False, True] + [True]*10, [True, False] + [True]*10])
        a, b, c = score["steps"][:3]
        self.assertEqual((a["first_error"], b["first_error"], c["first_error"]), (1, 1, 0))
        self.assertEqual((a["conditional"], b["conditional"], c["conditional"]), (.5, 0, None))
        self.assertEqual(c["passed"], 2)
        self.assertEqual(score["complete"], 0)

    def test_complete_and_invalid_traces(self):
        self.assertEqual(progress([[True]*12])["complete"], 1)
        for bad in ([], [[True]*11], [[False]*13], [[1]*12]):
            with self.assertRaises(ValueError):
                progress(bad)
