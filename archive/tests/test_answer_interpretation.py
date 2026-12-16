from collections import Counter
from datetime import date
from types import SimpleNamespace
import unittest

import numpy as np

from wirevm.tools.answer_interpretation import Associations, proposals
from wirevm.tools.discourse import Contract
from wirevm.tools.intervention import Act,Kind


def utterance(word):
    return word,'@a item text="'+word+'"'


class AnswerInterpretation(unittest.TestCase):
    def test_dialogues_are_counted_once_and_incomplete_names_are_not_expanded(self):
        items=[([utterance('mr'),utterance('mr'),utterance('Moon'),utterance('recent')],
                {'x':'Moon River','y':'2019-03-02'})]*8
        items+=[([utterance('other')],{'x':'Elsewhere'})]*16
        # The second association is too frequent to be uniquely separable in the shared phrase.
        self.assertNotIn(('mr',),Associations.learn(items).entries)
        bank=Associations.learn([([utterance('mr'),utterance('mr'),utterance('Moon')],{'x':'Moon River'})]*8+
                                [([utterance('recent')],{'y':'2019-03-02'})]*8+
                                [([utterance('other')],{'x':'Elsewhere'})]*12)
        self.assertEqual(bank.entries[('mr',)],('Moon River',8,8))
        self.assertNotIn(('moon',),bank.entries)
        self.assertNotIn(('recent',),bank.entries)
        self.assertEqual(bank.uses['x','Moon River'],8)

    def setUp(self):
        self.table=Associations({('mr',):('Moon River',9,10)},Counter({('place','Moon River'):9}))
        self.spec=dict(description='Name',is_categorical=False,possible_values=[])
        base=SimpleNamespace(evidence=SimpleNamespace(origin=date(2019,3,1)),
              policy=SimpleNamespace(dialogue=SimpleNamespace(sources=SimpleNamespace(fields={'s':{'place':self.spec}}))))
        self.policy=SimpleNamespace(base=base)

    def alternatives(self,asks,tx=False,learned=True):
        contract=Contract('s','find',('place',),(),tx,frozenset())
        d=SimpleNamespace(values={},projection=SimpleNamespace(contract=contract,grid={'place':[]}))
        msgs=[utterance('start')]+[utterance('mr') for _ in asks]
        return list(proposals(self.policy,self.table,msgs,asks,d,learned))

    def test_only_own_requested_role_and_latest_answer(self):
        ask=Act.ask('s',['place'])
        for actions in ([],[Act.ask('t',['place'])],[Act.ask('s',['other'])],[ask,Act(Kind.CONFIRM,'s')]):
            self.assertFalse(self.alternatives(actions))
        self.assertFalse(self.alternatives([ask],tx=True))
        self.assertFalse(self.alternatives([ask],learned=False))
        f,=self.alternatives([ask,ask])
        self.assertEqual((f.role,f.turn,f.values),('place',2,(None,'Moon River')))
        self.assertEqual(f.sources[1][0].channel,'table')
        self.assertEqual(f.select(np.zeros(2)),0)
        self.assertEqual(f.select(np.array([-1.,1.])),1)
        with self.assertRaises(ValueError):
            f.select(np.array([0.,float('nan')]))

    def test_reader_and_contract_must_support_the_alternative(self):
        self.assertEqual(dict(self.table.resolve(('mr',''),self.spec,None)),{})
        self.spec.update(is_categorical=True,possible_values=['Other'])
        self.assertFalse(self.alternatives([Act.ask('s',['place'])]))
