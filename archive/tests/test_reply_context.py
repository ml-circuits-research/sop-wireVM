"""Loading the new contextual policy must leave the live model unchanged."""
from pathlib import Path
import unittest
import numpy as np


class PriorStatement(unittest.TestCase):
    def test_matched_models_and_omitted_turn(self):
        from wirevm.tools import reply_context as state
        from wirevm.reading import Readings
        p=Path('experiments/e79_prior_statement')
        gs=Readings('rvss').known
        a,b,q,r=[state.encode([gs[t]]) for t in ['It was wonderful.','No, it was terrible.',
                                                  'What do you mean?','Yes.']]
        self.assertTrue(all((a,b,q,r)))
        for arm in ['pair','triple']:
            with np.load(p/(arm+'.npz'),allow_pickle=False) as weights:
                model=dict(weights)
            first=state.probabilities(model,a,q,r)
            second=state.probabilities(model,b,q,r)
            self.assertAlmostEqual(float(first.sum()),1,places=5)
            self.assertEqual(np.array_equal(first,second),arm=='pair')
            self.assertEqual(state.choose(model,a,q,[]),'')
            self.assertEqual(state.choose(model,a,[],r),'')
            if arm=='triple':
                self.assertEqual(state.choose(model,[],q,r),'')
