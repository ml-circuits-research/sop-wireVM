"""Structured controls only, without a reader or downloaded models."""
import unittest

from experiments.labyrinth_vss.grounded import evaluation, fit, fixture, target, training
from wirevm.tools.labyrinth.grounded import answer, begin, explore, menu, replay, run, step
from wirevm.sop import parse


class GroundedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.learned = fit()["learned"]

    def test_branch_isolation(self):
        w = fixture("branches", ("common", "repair"), 1, 0)
        original = begin(w)
        i, j = original.goals
        a = step(w, original, ("read", i))
        b = step(w, original, ("ask", -1))
        self.assertEqual(original, begin(w))
        self.assertEqual(a.active, (0, 1))
        self.assertEqual(b.active, (1,))
        self.assertEqual(b.cells[i].status, "new")
        valid = step(w, a, ("verify", i))
        stale = step(w, step(w, valid, ("read", j)), ("verify", j))
        self.assertEqual(stale.cells[j].status, "stale")
        self.assertNotIn(("answer", -1), menu(stale))
        fixed = step(w, step(w, stale, ("revise", j)), ("verify", j))
        self.assertEqual(fixed.cells[i], valid.cells[i])
        self.assertEqual(stale.cells[j].version, 0)
        self.assertEqual(fixed.cells[j].version, 1)
        with self.assertRaises(ValueError):
            step(w, stale, ("answer", -1))

    def test_exploration_prices_interruptions(self):
        w = fixture("same", ("common", "common"), 1, 2)
        distance, labels = explore(w)
        self.assertEqual(distance, 5)
        self.assertEqual(set(labels[begin(w)]), {("read", i) for i in begin(w).goals})

    def test_renaming_and_paired_interventions(self):
        train_names = {f.name for w in training() for f in w.fields}
        results = {}
        for _, label, w in evaluation(1):
            self.assertTrue(train_names.isdisjoint(f.name for f in w.fields))
            state, moves, sop = run(w, self.learned)
            self.assertEqual(replay(w, sop), state)
            expected = target(w)
            got = {k: v["value"] for k, v in answer(state).items()}
            if expected is None:
                self.assertEqual((state.stop, state.blocked, got), ("abstain", True, {}))
            else:
                self.assertEqual(got, expected)
            results[label] = (got, moves)
        self.assertEqual(results["distractor"], results["unchanged"])
        self.assertNotEqual(results["different"][0], results["swap"][0])
        self.assertNotIn(("ask", -1), results["ambiguity_removed"][1])
        self.assertIn(("ask", -1), results["revision_then_choice"][1])

    def test_replay_rejects_tampering_and_dangling_sources(self):
        w = fixture("replay", ("common", "diverge", "repair"), 1, 4)
        _, _, trace = run(w, self.learned)
        ids = set()
        for wire in parse(trace):
            self.assertNotIn(wire.id, ids)
            self.assertTrue(all(target_id in ids for _, target_id in wire.refs()))
            ids.add(wire.id)
        for changed in (trace.replace("source=$s", "source=$invalid", 1),
                        trace.replace('choice="1"', 'choice="0"', 1),
                        trace.replace("replay_1-z", "invented", 1)):
            self.assertNotEqual(trace, changed)
            with self.assertRaises(ValueError):
                replay(w, changed)

    def test_budget_is_not_impossibility(self):
        w = fixture("short", ("repair", "split"), 0, 1)
        state, calls, trace = run(w, self.learned, budget=1)
        self.assertEqual(len(calls), 1)
        self.assertEqual(replay(w, trace), state)
        self.assertEqual((state.stop, state.blocked, answer(state)), ("", False, {}))


if __name__ == "__main__":
    unittest.main()
