import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from wirevm import corpus, textdata, wireseq
from wirevm.sop import parse
try:
    import torch
except ImportError:
    torch = None


class Corpus(unittest.TestCase):
    def test_sharding_and_integrity(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(corpus, 'ROOT', Path(tmp)):
            rows = [(str(i), 'train', 0, '', 0, 'hello, "you"', '@a t x="hello"') for i in range(1000)]
            corpus.save('domain', rows, dict(reader='test'))
            parts = sorted(corpus.folder('domain').glob('part-*.csv'))
            self.assertEqual([len(f.read_text().splitlines()) for f in parts], [1000, 2])
            self.assertEqual(len(list(corpus.load('domain'))), 1000)
            with self.assertRaises(ValueError):
                corpus.save('domain', [('line\nbreak',)], {})
            self.assertEqual(len(list(corpus.load('domain'))), 1000)
            parts[1].write_text('invalid')
            with self.assertRaises(ValueError):
                list(corpus.load('domain'))
            corpus.save('domain', rows[:1], dict(reader='test'))
            self.assertEqual(len(list(corpus.load('domain'))), 1)
            self.assertFalse(parts[1].exists())

    def test_dialogue_split_and_rejection(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(corpus, 'ROOT', Path(tmp)):
            rows = [('a', 'test', 0, 'A', 0, 'hello', '@w t x="hello"'),
                    ('a', 'test', 1, 'B', 0, 'yes', '@w t x="yes"'),
                    ('b', 'train', 0, 'A', 0, 'hello', '@w t x="hello"'),
                    ('b', 'train', 1, 'B', 0, 'broken', '')]
            corpus.save('d', rows, dict(reader='test'))
            self.assertFalse(textdata.load('d', 'dialogue'))
            self.assertEqual(len(textdata.load('d', 'realize')), 3)
            reply, = textdata.load('d', 'reply', 'test')
            self.assertEqual(reply['turn']['text'], 'yes')
            self.assertEqual(len(reply['context']), 1)

    def test_reader_lines_preserve_embedded_at(self):
        wire = r'@w t x="mail \" @example"'
        self.assertEqual(corpus.multiline(wire + ' @z u'), wire + '\n@z u')

    def test_literal_less_than_is_not_control(self):
        wires = parse('@a t x="<" y="for (i < 5)"')
        back, errors = wireseq.tokens_to_wires(wireseq.wires_to_tokens(wires), prefix='o')
        self.assertFalse(errors)
        self.assertEqual(back[0].slots, wires[0].slots)


@unittest.skipUnless(torch, 'needs PyTorch')
class Chat(unittest.TestCase):
    def test_positions_and_no_future_leakage(self):
        from wirevm.vss import Positions
        enc = Positions('wireVSS', 64)
        a = enc.sentence('@a t ref=$b @b u x="Bob"')
        b = enc.sentence('@x t ref=$y @y u x="Ben"')
        self.assertTrue((a[0] == b[0]).all())
        self.assertFalse((a[1] == b[1]).all())
        self.assertEqual(len(Positions('circuitVSS', 64).sentence('@a t ref=$b @b u')), 1)

    def test_repeated_literals(self):
        from wirevm.decode_nl import align
        self.assertEqual(align(['go', 'go', 'we'], 'we go, go!'), ([2, 0, 1], [' ', ', ', '!']))
        self.assertIsNone(align(['go'], 'go now'))

    def test_search_can_reject_first_and_abstain(self):
        from wirevm import vss
        block = [(None, dict(circuits=[i])) for i in range(4)]
        with patch.object(vss, 'rank', return_value=[4, 3, 2, 1]):
            self.assertEqual(vss.evaluate(None, None, [block], [False]*4)['accepted'], 0)
            self.assertEqual(vss.evaluate(None, None, [block], [False, True, False, False])['correct'], 1)

    def test_model_archive(self):
        from wirevm import archive, vss
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'wire.zip'
            net = vss.Predictor(64, 1).eval()
            archive.pack(file, net, mode='wireVSS', width=64, layers=1)
            _, loaded = vss.load(file)
            seq = torch.randn(3, 4, 64)
            self.assertTrue(torch.allclose(loaded.cpu()(seq), net(seq), atol=.002))

    def test_predictor_decodes_relative_references(self):
        from wirevm import vss
        from wirevm.decode_vsa import generate
        from wirevm.sop import REF

        def next_vector(seq):
            return torch.eye(3, device=vss.DEVICE)[None, :seq.shape[1]]

        entries = [('a', (('k', REF, 1),)), ('b', ()), None]
        output = generate(next_vector, [[0, 0, 0]], entries, torch.eye(3, device=vss.DEVICE))
        self.assertEqual(output, '@w0 a k=$w1\n@w1 b')

    def test_int8_archive(self):
        from wirevm import archive, vss
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'model.zip'
            net = vss.Predictor(64, 1)
            archive.pack(path, net, int8=True, mode='circuitVSS', width=64, layers=1)
            _, restored = vss.load(path)
            for a, b in zip(net.parameters(), restored.cpu().parameters()):
                self.assertLess(float((a-b).detach().abs().max()), .002)

    def test_reference_contents_are_causal(self):
        from wirevm.vss import Positions
        from wirevm.decode_vsa import Prefix
        import numpy as np
        schema = {'types': {'a': {'slots': {
            'target': dict(required=True, many=False, kinds=['ref'], targets=['b'], options=[]) }},
            'b': {'slots': {'x': dict(required=True, many=False, kinds=['string'], targets=[], options=[])}}}}
        enc = Positions('wireVSS', 128, schema)
        a = enc.sentence('@a a target=$b @b b x="Bob"')
        b = enc.sentence('@a a target=$b @b b x="Ben"')
        np.testing.assert_array_equal(a[0], b[0])
        self.assertFalse(np.array_equal(a[1], b[1]))
        before = enc.sentence('@b b x="Bob" @a a target=$b')
        changed = enc.sentence('@b b x="Ben" @a a target=$b')
        self.assertFalse(np.array_equal(before[1], changed[1]))
        np.testing.assert_array_equal(before, enc.sentence('@q b x="Bob" @z a target=$q'))
        state = Prefix(enc)
        slots = [('target', 'ref', 1)]
        cand = state.candidate('a', slots)
        state.append('a', slots, cand)
        self.assertEqual(state.pending, {1: {'b'}})
        self.assertIsNone(state.candidate('a', slots))
        self.assertIsNone(state.candidate('a', [('target', 'ref', -1)]))
        end = [('x', 'str', 'Bob')]
        cand = state.candidate('b', end)
        np.testing.assert_array_equal(cand[0], a[1])
        state.append('b', end, cand)
        self.assertFalse(state.pending)
        self.assertIsNone(state.candidate('a', [('target', 'ref', -2)]))
        self.assertIsNone(state.candidate('a', [('target', 'ref', 0)]))
        with self.assertRaises(ValueError):
            enc.sentence('@a a target=$b @b a target=$a')
        with self.assertRaises(ValueError):
            enc.sentence('@a a target="no"')
        with self.assertRaises(ValueError):
            enc.sentence('@b b x="one" x="two"')

    def test_two_forward_references_must_agree(self):
        from wirevm.contracts import Contract
        c = Contract({'types': {'t': {'slots': {
            'one': {'targets': ['a', 'b'], 'required': False},
            'two': {'targets': ['c', 'b'], 'required': False},
            'three': {'targets': ['c'], 'required': False}}}}})
        p = c.advance('t', [('one', 'ref', 3)], [], {})
        other = c.advance('t', [('two', 'ref', 2)], ['t'], p)
        self.assertEqual(other, {3: {'b'}})
        self.assertIsNone(c.advance('t', [('three', 'ref', 1)], ['t','t'], other))
        self.assertEqual(p, {3: {'a', 'b'}})

    def test_independent_point_dimension(self):
        from wirevm import archive, vss
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'model.zip'
            net = vss.Predictor(width=64, layers=1, dim=257)
            archive.pack(path, net, mode='wireVSS', width=64, layers=1, dim=257)
            enc, restored = vss.load(path)
            self.assertEqual(enc.dim, 257)
            self.assertEqual(restored.project.weight.shape, (64, 257))
            self.assertEqual(restored.cpu()(torch.randn(2, 7, 257)).shape, (2, 7, 257))

    def test_ordered_encoding_preserves_case_and_slot_order(self):
        from wirevm.vss import Positions
        import numpy as np
        for mode in ['wireVSS', 'circuitVSS']:
            first = '@a t name="Bob Smith" k=$b k=$c @b x @c x'
            same = first.replace('@a', '@p').replace('@b', '@q').replace('$b', '$q')
            enc = Positions(mode, 512, ordered=True)
            expected = enc.sentence(first)
            np.testing.assert_array_equal(expected, enc.sentence(same))
            for variant in ['bob smith', 'Smith Bob']:
                self.assertFalse(np.allclose(expected, enc.sentence(first.replace('Bob Smith', variant))))
            self.assertFalse(np.allclose(expected, enc.sentence(first.replace('k=$b k=$c', 'k=$c k=$b'))))

    def test_lexicon_only_contains_training_circuits(self):
        from wirevm import lexicon
        with tempfile.TemporaryDirectory() as tmp, patch.object(corpus, 'ROOT', Path(tmp)):
            (Path(tmp) / 'README.md').write_text('test')
            path = Path(tmp) / 'dictionary.zip'
            sop = '@a t name="mail @example" ref=$b @b t'
            rows = [(str(i), split, 0, '', 0, 'text', text)
                    for i, (split, text) in enumerate([('train', sop), ('test', '@x u'), ('train', sop)])]
            corpus.save('d', rows, dict(release='release'))
            self.assertEqual(lexicon.pack('d', path)['circuits'], 1)
            self.assertEqual(list(lexicon.unpack(path, 'release')), [corpus.multiline(sop)])
            with self.assertRaises(ValueError):
                list(lexicon.unpack(path, 'other'))

@unittest.skipUnless(torch, 'needs PyTorch')
class FieldDecoding(unittest.TestCase):
    @staticmethod
    def schema():
        def slot(kind, targets=(), options=()):
            return dict(kinds=[kind], targets=list(targets), options=list(options),
                        required=True, many=True)
        return dict(types=dict(a=dict(slots=dict(link=slot('ref', ['b']), x=slot('string'))),
                               b=dict(slots=dict(y=slot('atom', options=['one', 'two'])))))

    def test_assemble_unseen_repeated_slots_without_wire_inventory(self):
        from wirevm.fields import Fields
        from wirevm.compose import Compose, materialize
        from wirevm.decode_vsa import Prefix
        from wirevm.sop import ATOM, REF, STR
        correct = [('a', (('x', STR, 'New Name'), ('link', REF, 2), ('x', STR, 'X'),
                          ('link', REF, 1), ('x', STR, 'X'), ('link', REF, 2))),
                   ('b', (('y', ATOM, 'one'), ('y', ATOM, 'two'))),
                   ('b', (('y', ATOM, 'two'),))]
        for mode, dim in [('wireVSS', 2048), ('circuitVSS', 4096)]:
            enc = Fields(mode, dim, self.schema())
            decoder = Compose(enc, None, ['x', 'X', 'Name'])
            decoder.context(['New Name'])
            points = enc.sentence(materialize(correct))
            if mode == 'wireVSS':
                state = Prefix(enc)
                for point, expected in zip(points, correct, strict=True):
                    entry, proposal = decoder.wire(point, state)
                    self.assertEqual(entry, expected)
                    state.append(*entry, proposal)
                self.assertFalse(state.pending)
                self.assertTrue(decoder.stopped(enc.atom('end:sentence'), state))
            else:
                self.assertEqual(decoder.circuit(points[0]), correct)
            decoder.context([])
            self.assertFalse(decoder.extra)

    def test_composed_model_can_generate_a_new_wire(self):
        from wirevm.fields import Fields
        from wirevm.compose import Compose
        from wirevm import vss
        enc = Fields('wireVSS', 2048, self.schema())
        points = enc.sentence('@w0 b y=two y=one y=two') + [enc.atom('end:sentence')]
        def predictor(seq):
            return torch.as_tensor(points[seq.shape[1]-1], device=vss.DEVICE)[None, None, :]
        decoder = Compose(enc, predictor, [])
        self.assertEqual(decoder.propose([enc.atom('start')]), ['@w0 b y=two y=one y=two'])
