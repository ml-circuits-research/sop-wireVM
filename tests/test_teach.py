"""Teaching a TWire (wirevm/teach): a small, fast run of the whole pipeline on tool.rem and tool.max, the gates
stopping a bad spec and a wrong TWire, and the committed benchmark replaying."""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from wirevm import schema, toy                                     # noqa: E402
from wirevm.policy import Featurizer, Policy                       # noqa: E402
from wirevm.twires import TWIRES, register                         # noqa: E402
from wirevm.teach import bench, data as D, pipeline as P, spec as S, formula  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), '..')
REM = os.path.join(ROOT, 'schemas', 'teach', 'rem.sop')
MAX = os.path.join(ROOT, 'schemas', 'teach', 'max.sop')
SMALL = {'train': 150, 'test_numbers': 40, 'test_words': 40, 'test_wording': 40, 'probe': 20}
PLUGINS = ('wirevm.tools.remainder', 'wirevm.tools.maximum')


def forget_plugins():
    """The registry is global: take the taught TWires out again, so that tests that count on the core set
    (test_search's plugin test) see it whatever the order."""
    for name in ('tool.rem', 'tool.max'):
        TWIRES.pop(name, None)
        schema.PARAMS.pop(name, None)
    for module in PLUGINS:
        sys.modules.pop(module, None)


class Teach(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.work, ignore_errors=True)
        forget_plugins()

    def test_formula_is_independent_and_closed(self):
        self.assertEqual(formula.evaluate('x - y * floor(x / y)', {'x': 24, 'y': 5}), 4)
        self.assertTrue(formula.evaluate('x % y != 0 and x > y', {'x': 24, 'y': 5}))
        with self.assertRaises(formula.FormulaError):
            formula.evaluate('__import__("os")', {})

    def test_generation_is_deterministic_and_in_the_micro_world_form(self):
        spec = P.load_spec(REM)
        a = S.generate(spec, {'train': 30, 'test_words': 10}, 3)
        b = S.generate(spec, {'train': 30, 'test_words': 10}, 3)
        self.assertEqual([p['sop'] for p in a['train']], [p['sop'] for p in b['train']])
        p = a['train'][0]                                          # the first seed, as written by hand
        self.assertEqual(p['text'], 'Ana has 24 apples. Each box holds 5 apples. Ana fills as many boxes as possible. '
                                    'How many apples are left over?')
        self.assertIn('@w2 syntax.clause form=declarative verb="has" subject=$w1 complement=$w3', p['sop'])   # as soplang-nlu reads it
        self.assertEqual(len(p['twins']), 3)
        self.assertTrue(all(t['answer'] != p['answer'] for t in p['twins']))
        held = S.held_out_items(spec)
        self.assertTrue(all(held & S.words_of_text(q['text']) for q in a['test_words']))

    def run_small(self, spec_path, name, curve_seeds=()):
        work = os.path.join(self.work, name)
        report = P.run(spec_path, work, seed=1, counts=SMALL, curve_seeds=curve_seeds, sizes=(20,),
                       bench_root=os.path.join(self.work, 'bench'), log=lambda *_: None)
        return work, report

    def test_rem_end_to_end(self):
        work, report = self.run_small(REM, 'rem', curve_seeds=(1,))
        self.assertIn('20', report['curve']['seeds']['1']['no_contrast'])
        self.assertEqual(report['result'], 'passed', report.get('why'))
        gates = {g['gate']: g for g in report['gates'] + report['evaluate']['gates']}
        self.assertTrue(all(g['pass'] for g in gates.values()))
        self.assertEqual(gates['kept_traces_replay']['value'], 1.0)
        after, before = report['evaluate']['after'], report['evaluate']['before']
        self.assertEqual(before['test_numbers']['use_called'], 0.0)              # the old model has no tool.rem
        self.assertGreaterEqual(after['test_numbers']['use'], 90.0)
        self.assertEqual(after['test_numbers']['contrast_called'], 0.0)
        self.assertLessEqual(before['old_families'] - after['old_families'], 2.0)
        # the fine-tuned model file keeps the new TWire and the old numbering
        model = Policy.load(os.path.join(work, 'model.npz'))
        self.assertEqual(model.f.added, ['tool.rem'])
        self.assertEqual(model.f.codes['tool.halt'], Featurizer().codes['tool.halt'])
        # the benchmark: held-out examples only, each replays; a second add adds nothing
        root = os.path.join(self.work, 'bench')
        n, failures = bench.verify(root)
        self.assertGreater(n, 0)
        self.assertEqual(failures, [])
        examples = bench.read(bench.file_of('tool.rem', root))
        self.assertTrue(all(e['split'].startswith('test_') for e in examples))
        self.assertEqual(P.bench_add(work, root=root)['added'], 0)

    def test_max_end_to_end(self):
        _, report = self.run_small(MAX, 'max')
        self.assertEqual(report['result'], 'passed', report.get('why'))
        self.assertGreaterEqual(report['evaluate']['after']['test_words']['use'], 90.0)

    def test_a_wrong_hand_answer_stops_the_pipeline(self):
        with open(REM, encoding='utf-8') as fh:
            text = fh.read()
        text = text.replace('numbers="x=24 y=5" answer=4', 'numbers="x=24 y=5" answer=5')
        path = os.path.join(self.work, 'wrong-seed.sop')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)
        report = P.run(path, os.path.join(self.work, 'wrong-seed'), counts=SMALL, curve_seeds=(), add_to_bench=False,
                       log=lambda *_: None)
        self.assertEqual(report['result'], 'stopped')
        self.assertIn('seeds_agree', ' '.join(report['why']))

    def test_a_wrong_twire_cannot_label_its_own_data(self):
        """A TWire with a bug (here: integer division instead of the remainder) is registered under the spec's
        name: the answers still come from the spec's formula, so the search finds no trace with it and the
        pipeline stops at the data gates."""
        spec = P.load_spec(REM)
        right = TWIRES['tool.rem']
        try:
            register('tool.rem', None, pure=lambda a, b: float(a // b) if b else None, fp=right.fp, tier=3)
            data = S.generate(spec, {'train': 60}, 2)
            D.discover(spec, data, 2)
            gates, _ = D.check(spec, data)
            failed = {g['gate'] for g in gates if not g['pass']}
            self.assertIn('seeds_traced', failed)
            self.assertIn('traces_kept', failed)
        finally:
            TWIRES['tool.rem'] = right

    def test_the_committed_benchmark_replays(self):
        n, failures = bench.verify()
        self.assertEqual(failures, [])


class Featurizer_add(unittest.TestCase):
    def test_a_new_twire_leaves_the_old_feature_numbers_alone(self):
        old = Featurizer()
        new = Featurizer()
        new.add('tool.pct')
        self.assertEqual({k: v for k, v in new.codes.items() if k != 'tool.pct'}, old.codes)
        self.assertEqual(new.codes['tool.pct'], max(old.codes.values()) + 1)
        p = toy.dataset(1, 3)[0]
        from wirevm.twires import load_plugin
        load_plugin('wirevm.tools.percent')
        vm = D.machine(p['sop'])
        calls_old, M_old = old.featurize(vm)
        new.vocab = dict(old.vocab)
        calls_new, M_new = new.featurize(D.machine(p['sop']))
        shared = [i for i, c in enumerate(calls_new) if c[0] != 'tool.pct']
        self.assertEqual([calls_new[i] for i in shared], calls_old)
        self.assertTrue((M_new[shared][:, :M_old.shape[1]] == M_old).all())


if __name__ == '__main__':
    unittest.main()
