"""Boundary and transfer checks on generic evidence. No authored syntax circuits."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from wirevm.tools.contract_grounding import (ContractGrounding, ContractPolicy, Evidence, Reading,
                                              Votes, evidence, surface)


def location(text,question=False):
    tokens = surface(text)
    return Reading(tokens,dict.fromkeys(range(len(tokens)),1),question)


class TestCounts(TestCase):
    def test_one_vote_per_role_excludes_self_and_penalizes_omission(self):
        v = Votes()
        e = Evidence('2','relation',0,0,1,1,0)
        for half in (0,1):
            for _ in range(10):
                v.observe(half,[({'first':e,'second':e},{'first':'2','second':'2'})]*3)
        self.assertIsNone(v.support('relation','first'))
        self.assertEqual(v.support('relation','third').hits,40)
        self.assertEqual(v.support('relation','third').trials,40)
        for _ in range(10):
            v.observe(1,[({'first':e,'second':e},{'first':'2','second':'2'}),({'first':e,'second':e},{})])
        self.assertIsNone(v.support('relation','third'))

    def test_missing_reading_and_undeclared_values(self):
        spec = ('quantity',('2','4'),{'card'},set())
        self.assertEqual(list(evidence(0,Reading(('two','cards'),{},False),None,*spec)),[])
        self.assertEqual(list(evidence(0,location('three cards'),None,*spec)),[])
        hit, = evidence(0,location('four cards'),None,*spec)
        self.assertEqual((hit.start,hit.end,hit.value,hit.anchor,hit.relation),(0,1,'4',1,'label-adjacent-wire'))

    def test_boolean_question_requires_a_supported_reply(self):
        spec = ('boolean',('True','False'),{'card'},set())
        q = location('include cards',True)
        self.assertEqual(list(evidence(2,location('maybe'),q,*spec)),[])
        self.assertEqual(list(evidence(2,location('yes'),None,*spec)),[])
        hit, = evidence(2,location('no'),q,*spec)
        self.assertEqual((hit.value,hit.step,hit.anchor_step),('False',2,1))


class TestScope(TestCase):
    def setUp(self):
        schema = [{'service_name':'s','slots':[dict(name='cards',description='Cards',is_categorical=True,
            possible_values=['1','2'])],'intents':[dict(name='get',description='Get',required_slots=['cards'],
            optional_slots={},is_transactional=False)]}]
        self.reader = ContractGrounding(schema,Mock())
        self.c = SimpleNamespace(name=('s','get'),required=('cards',))
        self.trace = [('one card',None,None),('anything else',None,None),('two cards',None,None)]

    @patch('wirevm.tools.contract_grounding.reading',side_effect=lambda text,sop:location(text))
    def test_conflicts_and_existing_choices(self,read):
        self.assertFalse(self.reader.read(self.trace,self.c,{}))
        self.trace[1] = ('previous result',None,(('older','read'),{},[]))
        self.assertEqual(self.reader.read(self.trace,self.c,{})['cards'].value,'2')
        self.assertFalse(self.reader.read(self.trace,self.c,{'cards':'1'}))

    def test_never_overrides_local_decision_or_abstention(self):
        base,grounding = Mock(),Mock()
        policy = ContractPolicy(base,grounding)
        for decision in (None,SimpleNamespace(projection=SimpleNamespace(movement=2))):
            base.propose.return_value = decision
            self.assertIs(policy.propose(self.trace),decision)
        grounding.read.assert_not_called()
