"""Independent checks of the information available to each control."""
from itertools import product
from unittest import TestCase

from reconstruct import (ACTIONS, collect, evidence, execute, hidden, infer,
                         mismatch, restricted, route)
from wirevm.tools.learn_map import Chart


def schedules(c, target, horizon, mode):
    successes = []
    for seq in product(ACTIONS, repeat=horizon):
        pos, count = 0, 0
        history, rules = (), {}
        for time, a in enumerate(seq):
            if count == len(target):
                break
            key = {'fixed': (), 'current': (c.marks[pos], count), 'full': history}[mode]
            rules[time, key] = a
            pos = c.edges[pos][a]
            history += ((a, c.marks[pos]),)
            count += int(c.marks[pos] == target[count])
        if count == len(target):
            successes.append(rules)
    return successes


def compatible(pair, target, horizon, mode):
    return any(all(a[k] == b[k] for k in a.keys() & b.keys())
               for a, b in product(*(schedules(c, target, horizon, mode) for c in pair)))


class Validation(TestCase):
    def test_controls_against_all_action_sequences(self):
        for i in range(12):
            pair = hidden(1000+i), hidden(2000+i)
            for target in ((1,), (2, 1), (3, 1, 3)):
                policy = route(pair, target)
                for horizon in range(5):
                    for mode in ('fixed', 'current', 'full'):
                        feasible = (policy.distance(policy.start) <= horizon if mode == 'full'
                                    else restricted(pair, target, horizon, mode == 'current'))
                        self.assertEqual(feasible, compatible(pair, target, horizon, mode))

    def test_extra_bit(self):
        # A visible signal disappears before the only decision.
        pair = tuple(Chart((0, 1+i, 0, 3, 0), (
            {0: 1, 1: 1}, {0: 2, 1: 2}, {i: 3, 1-i: 4},
            {0: 3, 1: 3}, {0: 4, 1: 4})) for i in ACTIONS)
        policy = route(pair, (3,))
        self.assertEqual(policy.distance(policy.start), 3)
        self.assertFalse(restricted(pair, (3,), 3, True))
        for i, c in enumerate(pair):
            self.assertEqual(execute(policy, (3,), c), (0, 0, i))

    def test_account_for_queries(self):
        truth = hidden(3000)
        origin, walks = collect(truth, 3000)
        known = evidence(origin, walks)
        actual = []
        def probe(word):
            actual.append(word)
            return truth.observe(word)
        candidate, queried, status = infer(known, walks, probe)
        self.assertEqual(status, 'returned')
        self.assertEqual(actual, queried)
        self.assertFalse(known.keys() & set(queried))
        self.assertIsNone(mismatch(candidate, walks))
        self.assertTrue(all(truth.observe(p) == value for p, value in known.items()))
