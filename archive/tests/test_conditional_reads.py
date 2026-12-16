from types import SimpleNamespace
import unittest
from unittest.mock import patch

import torch

from wirevm.tools.conditional_action import Alternatives
from wirevm.tools.conditional_reads import ConditionalReads


class ConditionalReadsTests(unittest.TestCase):
    def test_average_action_probabilities_and_never_issue_a_transaction(self):
        def model(p):
            # An extreme log score in a single member must not outweigh the other probabilities.
            class Stub:
                def __call__(self,*args):
                    return ()
                def combine(self):
                    return torch.tensor([[(1.-p)*.5,(1.-p)*.5,p,0.]]).log()
            return Stub()
        actor=ConditionalReads(None,None,None,None,None,0,(model(1.),model(.1),model(.1)))
        contract=SimpleNamespace(transactional=False)
        decision=SimpleNamespace(complete=True,values={'k':'x'},projection=SimpleNamespace(contract=contract))
        features=torch.zeros(1,1,91)
        candidates=[Alternatives(decision,decision)]
        with patch('wirevm.tools.conditional_reads.current_options',return_value=(candidates,None,features)):
            self.assertIsNone(actor.propose([]))
            actor.models=(model(.9),model(.8),model(.85))
            self.assertIs(actor.propose([]),decision)
            contract.transactional=True
            self.assertIsNone(actor.propose([]))
            features[...,4]=1.
            self.assertIsNone(actor.propose([]))
            actor.models=(model(float('nan')),model(.95),model(.99))
            self.assertIsNone(actor.propose([]))

    def test_hidden_actor_rejects_recorded_system_speech(self):
        actor=ConditionalReads(None,None,None,None,None,0,())
        with self.assertRaises(ValueError):
            actor.propose([('a',None,None),('response',None,None),('b',None,None)])
