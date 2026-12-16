import unittest
from dataclasses import replace
import numpy as np

from wirevm.tools.discourse import Contract
from wirevm.tools.intervention import Act, Kind, Menu, unique_contract


class InterventionContracts(unittest.TestCase):
    def setUp(self):
        self.method = Contract('s','m',('a',),('b',),True,frozenset())

    def test_request_is_a_set_but_service_matters(self):
        self.assertEqual(Act.ask('s',['a','b']),Act.ask('s',['b','a']))
        self.assertNotEqual(Act.ask('s',['a']),Act.ask('t',['a']))
        with self.assertRaises(ValueError):
            Act.ask('s',['a','a'])
        with self.assertRaises(ValueError):
            Act.ask('s',[])

    def test_draft_is_immutable_and_binds_arguments_and_contract(self):
        values = {'a':'x'}
        draft = Act.propose(self.method,values,True)
        original = Act.propose(self.method,values)
        values['a'] = 'y'
        self.assertTrue(original.follows(draft))
        self.assertFalse(Act.propose(self.method,values).follows(draft))
        self.assertFalse(Act.propose(self.method,{'a':'x','b':'y'}).follows(draft))
        self.assertFalse(Act.propose(replace(self.method,method='other'),{'a':'x'}).follows(draft))
        self.assertFalse(original.follows(None))
        self.assertFalse(original.follows(Act.ask('s',['a'])))
        self.assertFalse(original.follows(Act(Kind.STOP)))

    def test_invalid_contract_is_never_a_draft(self):
        for case in ({},{'a':'x','extra':'v'}):
            with self.assertRaises(ValueError):
                Act.propose(self.method,case,True)
        other = replace(self.method,method='other')
        self.assertIsNone(unique_contract((self.method,other),'s',{'a':'x'}))
        self.assertEqual(unique_contract((self.method,),'s',{'a':'x'}),self.method)
        read = replace(self.method,transactional=False)
        self.assertTrue(Act.propose(read,{'a':'x'}).follows(None))
        with self.assertRaises(ValueError):
            Act.propose(read,{'a':'x'},True)

    def test_mask_keeps_the_menu_and_the_original_observation(self):
        choice = (Act(Kind.STOP),Act.ask('s',['a']))
        a = Menu(choice,np.ones((2,7)),3)
        b = a.masked()
        self.assertEqual(a.choices,b.choices)
        self.assertTrue((a.features==1).all())
        self.assertTrue((b.features[:,:3]==1).all())
        self.assertTrue((b.features[:,3:]==0).all())
