import unittest
from types import SimpleNamespace
from wirevm.reading import Readings
from wirevm.tools.shared_names import SharedNames,resolve_after,Edit


class SharedSurfaces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = "I'm sorry you lost your keys."
        cls.other = "I'm sorry you found your keys."
        reader = Readings('rvss').known
        cls.before = reader[cls.source]
        cls.after = reader[cls.other]
        cls.item = (cls.source,cls.before,None)
        cls.names = SharedNames({('lost',):'found'})

    def test_only_supported_words_on_active_user_turns(self):
        self.assertFalse(self.names.edits(self.source,self.after,0))
        self.assertFalse(self.names.edits(self.source,self.before,1))
        self.assertFalse(self.names.edits(self.source,None,0))
        self.assertFalse(self.names.edits(self.source,self.before,3))
        self.assertEqual(self.names.edits(self.source,self.before,0),
                         (Edit(0,14,18,('lost',),'found'),))
        with self.assertRaises(ValueError):
            self.names.episode([self.item,self.item])

    def test_history_is_not_overwritten(self):
        prefix = [self.item,(self.source,self.before,(('s','m'),{},[])),self.item]
        edits = self.names.episode(prefix)
        self.assertEqual([e.step for e in edits],[2])
        self.assertEqual(self.names.alternate(prefix,edits,lambda _:None),prefix)
        view = self.names.alternate(prefix,edits,{self.other:self.after}.__getitem__)
        self.assertEqual(view[:2],prefix[:2])
        self.assertEqual(prefix[-1],self.item)
        self.assertEqual(view[-1],(self.other,self.after,None))

    def test_overlaps_reject_conflicting_readings(self):
        table = SharedNames({('lost',):'found',('lost','your'):'gave'})
        self.assertEqual(table.episode([self.item]),())
        with self.assertRaises(ValueError):
            self.names.apply(self.other,self.names.episode([self.item]))
        with self.assertRaises(ValueError):
            SharedNames.load(b'expression,meaning\na,b\na,c\n')

    def test_late_form_requires_the_selected_address(self):
        edits = self.names.episode([self.item])
        a = SimpleNamespace(typed=(),quotes=(),value='lost')
        d = SimpleNamespace(values={'k':'lost'},projection=SimpleNamespace(
            contract=SimpleNamespace(service='s'),selected={'k':a}))
        fields = {'s':{'k':{'is_categorical':False}}}
        def after():
            return resolve_after(d,edits,fields,[self.item])['k']
        self.assertEqual(after(),'lost')
        a.quotes = ((0.,0,14,18),)
        self.assertEqual(after(),'found')
        fields['s']['k'] = {'is_categorical':True,'possible_values':['lost']}
        self.assertEqual(after(),'lost')
        fields['s']['k']['possible_values'].append('found')
        a.typed = (SimpleNamespace(act='@result'),)
        self.assertEqual(after(),'lost')
