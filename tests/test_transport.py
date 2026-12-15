"""Invariants for learned role changes independent of any dataset vocabulary."""
from dataclasses import replace
import unittest
import numpy as np

from wirevm.tools import discourse as m
from wirevm.tools import transport as t


def schema():
    return [dict(service_name=service,
                 slots=[dict(name=key, description=key+' coordinate', possible_values=[])
                        for key in ('x', 'y', 'z')],
                 intents=[dict(required_slots=['y'], optional_slots={}, name='move',
                               description='visit', is_transactional=False)])
            for service in ('A', 'B')]


def state(*extra):
    return m.Position([
        m.Event(0, (m.Link(0, '', '', 'x', 'a', (0, 1)), *extra)),
        m.Event(1, (), marks=(('A', 'echo', 'y'),)),
        m.Event(2, ())], dict(acts=('echo',), tags=(), shapes=()))


class Transfer(unittest.TestCase):
    def setUp(self):
        self.atlas = t.Atlas(schema())
        self.first, self.second = m.contracts(schema())

    def test_no_demand_on_other_service_no_hops_no_side_effects(self):
        old = state()
        item, = t.candidates(old, self.atlas)
        self.assertEqual(item[:2], ('A', 'y'))
        p = t.Projected(old, [item[:3]])
        self.assertEqual(list(p.supported([self.first, self.second])), [self.first])
        self.assertTrue(p.possible(self.first, {'y': 'a'}))
        self.assertFalse(p.possible(self.second, {'y': 'a'}))
        self.assertFalse(old.possible(self.first, {'y': 'a'}))
        pick = m.resolve(p, self.first, [1.]).bindings[0]
        self.assertEqual(pick.origin, old.links['x']['a'][0])
        self.assertEqual(pick.step, 0)
        with self.assertRaises(ValueError):
            t.Mapped.via(pick, 'A', 'z')

    def test_training_mask_matches_an_absent_target(self):
        link = m.Link(0, '', '', 'y', 'a', (0, 1))
        observed = state(link)
        self.assertEqual(list(t.candidates(observed, self.atlas)), [])
        masked = list(t.candidates(observed, self.atlas, training=True))
        self.assertEqual(masked, list(t.candidates(state(), self.atlas)))
        with self.assertRaises(ValueError):
            t.Projected(observed, [masked[0][:3]])

    def test_no_lift_from_an_identical_role_or_a_missing_value(self):
        with self.assertRaises(ValueError):
            t.Mapped.via(m.Link(1, 'A', 'act', 'x', 'v'), 'B', 'x')
        with self.assertRaises(ValueError):
            t.Projected(state(), [('A', 'y', [m.Link(0, 'A', 'act', 'x', 'a'),
                                             m.Link(0, 'A', 'act', 'z', 'b')])])
        with self.assertRaises(ValueError):
            t.Projected(state(), [('A', 'y', [m.Link(10, 'A', 'act', 'x', 'a')])])
        p = t.Projected(state(), [])
        self.assertFalse(p.possible(self.first, {'y': 'z'}))

    def test_rename_is_a_bijection_after_grounding(self):
        a, b = state(), state()
        source = b.links['x']['a'][0]
        b.links['x'] = {42: [replace(source, value=42)]}
        source_a, = t.candidates(a, self.atlas)
        source_b, = t.candidates(b, self.atlas)
        self.assertEqual(source_a[3:], source_b[3:])
        zero, one = t.project([a, b], self.atlas, (lambda rows: -np.ones(len(rows)),
                                                      lambda rows: np.ones(len(rows))))
        self.assertFalse(zero[0].possible(self.first, {'y': 'a'}))
        self.assertTrue(one[0].possible(self.first, {'y': 'a'}))
        self.assertTrue(one[1].possible(self.first, {'y': 42}))
