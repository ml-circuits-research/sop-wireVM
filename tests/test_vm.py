import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from wirevm import VM, Refused, TWIRES, parse, serialize          # noqa: E402
from wirevm.kb import MemoryKB, SqliteKB, normal                  # noqa: E402
from wirevm.twires import load_plugin                             # noqa: E402

# Two facts of GSM8K's first problem ("Natalia sold clips to 48 of her friends in April, and then she sold
# half as many clips in May"), as circuits of the syntax schema of soplang-nlu.
CLIPS = '''
@w1 syntax.clause form=declarative verb="sold" subject=$w2 complement=$w3
@w2 syntax.nominal head="Natalia"
@w3 syntax.nominal dependent="48" head="clips"
@w4 syntax.clause form=declarative verb="sold" subject=$w5 complement=$w6
@w5 syntax.nominal head="she"
@w6 syntax.nominal dependent="half" dependent="as" dependent="many" head="clips"
'''
KB = '@k.half k.number word="half" value=0.5\n@k.dozen k.number word="dozen" value=12\n@k.berry k.thing word="berry" kind=fruit'


class Sop(unittest.TestCase):
    def test_round_trip(self):
        text = '@c1 syntax.clause form=imperative verb="say \\"hi\\"" complement=$n1 complement=$n2\n@n1 syntax.nominal head="a b"'
        self.assertEqual(serialize(parse(text + '\n@n2 syntax.nominal head="x"  # note')).split('\n')[:2], text.split('\n'))

    def test_errors(self):
        for bad in ('x y', '@a', '@a t k=', '@a t k="open', '@a t k=?v'):
            with self.assertRaises(ValueError):
                parse(bad)


class Machine(unittest.TestCase):
    def test_trace_with_kb(self):
        vm = VM(kb=MemoryKB(KB))
        vm.load(CLIPS)
        self.assertEqual([w.get('value') for w in vm.numbers()], ['48'])
        self.assertEqual(vm.wmem['q1'].get('unit'), 'clips')
        self.assertEqual(vm.step(vm.call('tool.kb-find', about='w6')), ['k.half'])
        self.assertEqual(vm.step(vm.call('tool.mul', a='q1', b='k.half')), ['r1'])
        self.assertEqual(vm.step(vm.call('tool.add', a='q1', b='r1')), ['r2'])
        vm.step(vm.call('tool.halt', answer='r2'))
        self.assertTrue(vm.halted)
        self.assertEqual(vm.answer, 72)
        self.assertEqual([str(t) for t in vm.trace], [
            '@t1 tool.kb-find about=$w6', '@t2 tool.mul a=$q1 b=$k.half', '@t3 tool.add a=$q1 b=$r1', '@t4 tool.halt answer=$r2'])
        self.assertEqual(str(vm.wmem['r2']), '@r2 vm.num value=72 by=$t3')
        self.assertEqual(vm.origin['k.half'], 't1')
        with self.assertRaises(Refused):
            vm.step(vm.call('tool.add', a='q1', b='r1'))
        # the whole run is one circuit that parses again
        self.assertEqual(len(parse(serialize(vm.circuit()))), len(vm.wmem) + 4)

    def test_number_words_of_real_text(self):
        # the words as soplang-nlu's wordsOf cuts them in GSM8K questions
        vm = VM()
        vm.load('@w1 syntax.nominal dependent="20" dependent="000" head="dollars"\n'
                '@w2 syntax.nominal dependent="22kg" dependent="3rd" dependent="10:45" dependent="1.5" head="bags"\n'
                '@w3 syntax.nominal dependent="2" dependent="500" dependent="000" head="x"\n@w4 syntax.nominal head="12"')
        got = [(w.get('value'), w.get('unit'), w.get('form')) for w in vm.numbers()]
        self.assertEqual(got, [('20000', 'dollars', None), ('22', 'kg', None), ('3', 'bags', 'ordinal'),
                               ('10.75', 'bags', 'time'), ('1.5', 'bags', None), ('2500000', 'x', None), ('12', None, None)])

    def test_refusals_change_nothing(self):
        vm = VM()
        vm.load(CLIPS)
        size = len(vm.wmem)
        for call in (vm.call('tool.add', a='q1', b='w2'), vm.call('tool.add', a='q1', b='nope'), vm.call('tool.nope', a='q1'),
                     vm.call('tool.add', a='q1'), vm.call('tool.div', a='q1', b='q1')):
            if call.type == 'tool.div':
                vm.wmem['q1'].slots[0] = ('value', 'atom', '0')
            with self.assertRaises(Refused):
                vm.step(call)
        self.assertEqual((vm.trace, len(vm.wmem)), ([], size))

    def test_wmem_only_grows_and_ctxt_is_promoted(self):
        session = {}
        vm = VM(ctxt=session)
        vm.load(CLIPS)
        before = set(vm.wmem)
        vm.step(vm.call('tool.add', a='q1', b='q1'))
        vm.step(vm.call('tool.mul', a='q1', b='q1'))        # not used by the answer
        self.assertTrue(before < set(vm.wmem))
        self.assertEqual(session, {})
        vm.step(vm.call('tool.halt', answer='r1'))
        # promoted: the answer, the call that made it, the number it used and the nominal it stands on
        self.assertEqual(sorted(session), ['p1.q1', 'p1.r1', 'p1.t1', 'p1.w3'])
        self.assertEqual(str(session['p1.r1']), '@p1.r1 vm.num value=96 by=$p1.t1')
        # a later problem of the same session finds it again
        vm2 = VM(ctxt=session, name='p2')
        vm2.load('@w1 syntax.clause form=interrogative verb="sell" complement=$w2\n@w2 syntax.nominal dependent="How" dependent="many" head="clips"')
        # the whole earlier chain comes, as one statement: the number, its nominal, the call and the result
        self.assertEqual(sorted(vm2.step(vm2.call('tool.ctx-find', about='w2'))), ['p1.q1', 'p1.r1', 'p1.t1', 'p1.w3'])
        self.assertEqual(vm2.value('p1.r1'), 96)

    def test_context_statements_and_what_is_in_force(self):
        session = {}
        t1 = VM(ctxt=session, name='t1')
        t1.remember('@w1 syntax.clause form=declarative verb="has" subject=$w2 complement=$w3\n'
                    '@w2 syntax.nominal head="Ana"\n@w3 syntax.nominal dependent="5" head="boxes"')
        t1.remember('@c1 vm.bound unit="pencils" maximum=100')
        t2 = VM(ctxt=session, name='t2')
        t2.load('@w1 syntax.clause form=interrogative verb="have" subject=$w2 complement=$w3\n'
                '@w2 syntax.nominal head="Ana"\n@w3 syntax.nominal dependent="How" dependent="many" head="pencils"')
        # the limit in force came by itself; the earlier statement comes only when it is asked for
        self.assertEqual(t2.origin['t1.c1'], 'context')
        self.assertNotIn('t1.w1', t2.wmem)
        self.assertEqual(t2.step(t2.call('tool.ctx-find', about='w2')), ['t1.w1', 't1.w2', 't1.w3'])
        self.assertEqual(str(t2.wmem['t1.w1']), '@t1.w1 syntax.clause form=declarative verb="has" subject=$t1.w2 complement=$t1.w3')

    def test_tolerant_lookup(self):
        self.assertEqual([normal(w) for w in ('dozens', 'berries', 'boxes', 'glass', 'walking')], ['dozen', 'berry', 'box', 'glass', 'walk'])
        kb = MemoryKB(KB)
        self.assertEqual(kb.labels_for('Dozen'), (['dozen'], 'exact'))
        self.assertEqual(kb.labels_for('dozens'), (['dozen'], 'normal'))
        self.assertEqual(kb.labels_for('berries'), (['berry'], 'normal'))
        self.assertEqual(kb.labels_for('dozzen'), (['dozen'], 'near'))
        self.assertEqual(kb.labels_for('zebra'), ([], None))
        self.assertEqual(kb.find(['dozens'], 4, upto=('exact',)), [])
        kb.semantic = lambda words, k: ['dozen'] if words == ['twelve-pack'] else []
        self.assertEqual(kb.labels_for('twelve-pack'), (['dozen'], 'semantic'))

    def test_sqlite_kb(self):
        with tempfile.TemporaryDirectory() as d:
            kb = SqliteKB(os.path.join(d, 'kb.sqlite'))
            kb.add_many([(1, '@k.dozen k.number word="dozen" value=12', ['dozen'], 0),
                         (2, '@k.week k.number word="week" value=7 unit="day"', ['week'], 0),
                         (3, '@k.dozen2 k.note word="dozen" text="a group of twelve"', ['dozen'], 5)])
            self.assertEqual(kb.size, 3)
            self.assertEqual([w.id for w in kb.find(['Dozen'], 4)], ['k.dozen', 'k.dozen2'])
            self.assertEqual([w.id for w in kb.find(['dozens'], 1)], ['k.dozen'])
            self.assertEqual([w.id for w in kb.find(['weeek'], 4)], ['k.week'])
            vm = VM(kb=kb)
            vm.load('@w1 syntax.nominal dependent="3" dependent="dozens" head="eggs"')
            vm.step(vm.call('tool.kb-find', about='w1'))
            vm.step(vm.call('tool.mul', a='q1', b='k.dozen'))
            self.assertEqual(vm.value('r1'), 36)
            kb.db.close()


class Registry(unittest.TestCase):
    def test_proposed_contracts_are_valid_schema(self):
        from wirevm import schema
        root = os.path.join(os.path.dirname(__file__), '..', 'archive', 'schemas', 'proposed', 'narrative.sop')
        names = schema.add_file(root)
        self.assertEqual(names, ['tool.at', 'tool.compose', 'tool.events', 'tool.realize', 'tool.summarize', 'tool.timeline'])
        self.assertEqual(schema.PARAMS['tool.compose'], [('content', 'wire'), ('spec', 'wire')])
        self.assertNotIn('tool.compose', TWIRES)                       # declared, not built
        root = os.path.join(os.path.dirname(__file__), '..', 'archive', 'schemas', 'proposed', 'decomposition.sop')
        self.assertEqual(schema.add_file(root), ['tool.solve', 'tool.split'])

    def test_minimal_set(self):
        core = sorted(n for n, t in TWIRES.items() if t.tier <= 2)
        self.assertEqual(core, ['tool.add', 'tool.ctx-find', 'tool.div', 'tool.halt', 'tool.kb-find', 'tool.mul', 'tool.sub'])

    def test_plugins(self):
        vm = VM()
        vm.load('@w1 syntax.nominal dependent="20" head="percent"\n@w2 syntax.nominal dependent="50" head="dollars"')
        load_plugin('wirevm.tools.percent')
        self.assertEqual(vm.step(vm.call('tool.pct', a='q1', b='q2')), ['r1'])
        self.assertEqual(vm.value('r1'), 10)
        load_plugin('wirevm.tools.memory')
        vm.step(vm.call('tool.save', wire='r1'))
        vm.step(vm.call('tool.drop', wire='w1'))
        self.assertIn('r1', vm.ctxt)
        self.assertNotIn('w1', vm.wmem)


if __name__ == '__main__':
    unittest.main()
