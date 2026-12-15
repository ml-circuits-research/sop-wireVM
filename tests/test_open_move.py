"""The same rVSS circuit can have different dialogue functions."""
from pathlib import Path
import unittest
import numpy as np
from wirevm.tools import open_move
from wirevm.reading import Readings


class OpenMove(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = Readings('rvss')
        with np.load(Path('experiments/e76_open_move/state.npz'),allow_pickle=False) as net:
            cls.network = dict(net)

    def test_known_operation_changes_short_reply(self):
        for text in ('That sounds good.','Yes, that is correct.'):
            g = [self.reader.known[text]]
            self.assertEqual(open_move.predict(self.network,g,['OFFER']),'SELECT')
            self.assertEqual(open_move.predict(self.network,g,['CONFIRM']),'AFFIRM')

    def test_state_is_a_set(self):
        g = [self.reader.known['That sounds good.']]
        self.assertEqual(open_move.features(g,['OFFER','INFORM']),
                         open_move.features(g,['INFORM','OFFER','OFFER']))
        self.assertTrue(set(open_move.features(g,lexical=True))<set(open_move.features(g)))

    def test_no_guess_on_failed_reading(self):
        for g in [[],[None],[self.reader.known['That sounds good.'],None]]:
            self.assertEqual(open_move.predict(self.network,g,['CONFIRM']),'')
