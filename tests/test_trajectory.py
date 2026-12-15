"""Authorization-free projection of movements and temporal links."""
import gzip
import json
from pathlib import Path
import unittest

import numpy as np

from wirevm.tools import discourse as m, trajectory as t, value_frames as vf


class Trajectory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1]/'readings'/'dialogue-rvss.jsonl.gz'
        with gzip.open(path, 'rt') as fh:
            cls.sop = {r['text']: r['sop'] for r in map(json.loads, fh)}
        cls.a = m.Contract('local', 'alpha', ('x',), (), False, frozenset({'a'}))
        cls.b = m.Contract('local', 'beta', ('y',), ('x',), True, frozenset({'b'}))

    def test_only_prior_observations_supply_results(self):
        observed = (self.a.name, {'x': '30'}, [{'y': 'Rome'}, {'y': 'Milan'}])
        with self.assertRaises(ValueError):
            t.event(1, 'Hi!', self.sop['Hi!'], {}, 'USER', observed)
        before = t.event(1, 'Hi!', self.sop['Hi!'], {}, 'SYSTEM', observed)
        self.assertEqual([l.value for l in before.links], ['30'])
        msg = 'The museum is in Rome.'
        located = t.event(1, msg, self.sop[msg], {}, 'SYSTEM', observed)
        self.assertEqual([(l.value, l.act) for l in located.links], [('30', '@call'), ('Rome', '@result')])

    def test_ambiguous_argument_remains_unresolved(self):
        older = t.event(1, 'Hi!', None, {}, 'SYSTEM', (self.a.name, {'x': 'one'}, []))
        newer = t.event(3, 'Hi!', None, {}, 'SYSTEM', (self.a.name, {'x': 'two'}, []))
        state = m.Position([older, newer, m.Event(4, ())], t.vocabulary())
        self.assertIsNone(t.select_bindings(state, self.a, [.1, .1]))
        self.assertIsNone(t.select_bindings(state, self.b, []))
        best = t.select_bindings(state, self.a, [.2, .1])
        self.assertEqual(best.bindings, older.links)

    def test_permutation_covariance(self):
        for project in (t.menu_points, lambda opts: t.local_frame(opts, self.b.name)):
            x = project((self.a, self.b))
            y = project((self.b, self.a))
            np.testing.assert_array_equal(x, y[[0, 1, 3, 2]])

    def test_session_separates_observations_from_predictions(self):
        class Choose:
            def reset(self):
                self.steps = 0

            def advance(self, previous_sop, reading, menu, anchor):
                self.steps += 1
                return np.array([0, 0, 1]) if anchor else None

        catalog = [dict(service_name='s', intents=[dict(name='m', required_slots=['x'],
                        optional_slots=[], is_transactional=False, description='read')])]
        session = t.Session(catalog, Choose(), lambda features: np.ones(len(features)), {})
        msg = ('Hi!', self.sop['Hi!'])
        self.assertIsNone(session.observe(msg))
        with self.assertRaises(ValueError):
            session.observe(msg)
        seen = (('s', 'm'), {'x': 'known'}, [])
        move, proposal = session.observe(msg, previous=(*msg, seen))
        self.assertEqual(move, 2)
        self.assertEqual(proposal.bindings[0].step, 1)
        self.assertEqual(proposal.bindings[0].value, 'known')
        again = session.observe(msg, previous=(*msg, None))
        self.assertEqual(again, (move, proposal))
        self.assertEqual(session.selector.steps, 3)
        session.reset()
        self.assertIsNone(session.observe(msg))
        self.assertEqual(session.selector.steps, 1)

    def test_clock_dependency_and_nonoverlapping_tokens(self):
        words = m.surface('March 4th at 5:11 pm.')
        self.assertEqual(list(vf.spans(words, 2020)),
                         [((0, 2), 'day', '2020-03-04'), ((3, 6), 'minute', '17:11')])
        self.assertEqual(list(vf.spans(words, None)), [((3, 6), 'minute', '17:11')])
        self.assertFalse(list(vf.spans(m.surface('February 29th'), 2019)))
        self.assertFalse(list(vf.spans(m.surface('July 1, 2030'), 2019)))
        self.assertFalse(list(vf.spans(m.surface('tomorrow at 6'), 2019)))

    def test_units_are_inferred_and_evidence_needs_reading(self):
        types, year = vf.units({((), 'p', '2019-04-04'), ((), 'q', '10:00'),
                                ((), 'q', 'unknown'), ((), 'r', '00:00')})
        self.assertEqual((types, year), ({'p': 'day', 'r': 'minute'}, 2019))
        codec = vf.Codec(types, ('p', 'q'), year)
        for sop in (None, self.sop['Hi!']):
            self.assertFalse(codec.links(0, 'March 10th', sop, '@user'))


if __name__ == '__main__':
    unittest.main()
