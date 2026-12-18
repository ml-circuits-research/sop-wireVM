"""No GPU or paid inference. Verify budget matching, restoration and loss accounting."""
from unittest import TestCase,main
from unittest.mock import patch
import numpy as np
import torch
from paired import assignments, update, training_source

class Matched(TestCase):
    def test_source_requires_explicit_opt_in_and_can_reopen_frozen_inputs(self):
        for design in ('soda','open'):
            source = dict(seed="fresh",design=design,purpose="training",criterion="any-commit")
            self.assertEqual(training_source(source, True),source)
            self.assertEqual(training_source(source),source)
            with self.assertRaises(ValueError):
                training_source(source, False)
            for invalid in (dict(purpose="evaluation"), dict(design="transfer"), dict(criterion=None),
                            dict(seed="pilot"), dict(partition="unfinished")):
                with self.assertRaises(ValueError):
                    training_source({**source,**invalid})
        with self.assertRaises(ValueError):
            training_source(dict(seed="fresh",design="observed"), True)

    def test_calibration_and_transfer_are_excluded_with_or_without_votes(self):
        for data in [dict(seed="pilot"),dict(seed="pilot",design="observed"),
                     dict(seed="fresh",design="recheck"),dict(seed="fresh",design="transfer"),
                     dict(seed="fresh",purpose="evaluation"),{}]:
            with self.assertRaises(ValueError):
                training_source(data)
        for design in [None,"observed","board","varied"]:
            self.assertEqual(training_source(dict(seed="fresh",design=design))["purpose"],"training")

    def test_budget_and_replacement(self):
        modules=dict(common=[61,4,1.], a=[5,1,2.], b=[6,1,3.])
        groups=np.array_split(np.arange(89),7)
        def plan():
            return list(assignments(groups,8,modules,731))
        x,y=plan(),plan()
        ids=[]
        for original,lhs,rhs in zip(groups,x,y,strict=True):
            for a,b in zip(lhs,rhs,strict=True):
                np.testing.assert_array_equal(a,b)
            main,removed,extra=lhs
            np.testing.assert_array_equal(np.sort(np.concatenate((main,removed))),original)
            self.assertEqual(len(removed),len(extra))
            ids.extend(extra)
        self.assertEqual(len(ids),round(8*(5*2+6*3)/11))
        self.assertEqual(set(ids),set(range(8)))
        self.assertLessEqual(np.ptp(np.bincount(ids)),1)
        with self.assertRaises(ValueError):
            list(assignments(groups,0,modules,731))

    def test_loss_is_weighted_by_decisions_and_unknown_roles_stay_neutral(self):
        net=torch.nn.Module()
        net.messages=torch.nn.Embedding(3,1)
        torch.nn.init.zeros_(net.messages.weight)
        opt=torch.optim.SGD(net.parameters(),lr=1.)
        class Bank:
            actions=np.array([1,3])
            def batch(self,idx):return idx[0]
        def fake(net,i):
            return net.messages.weight.sum()*(i+1)*.1+1.,None,Bank.actions[i]
        with patch('paired.loss',fake):
            obj,n=update(net,opt,[(Bank(),np.array([0])),(Bank(),np.array([1]))])
        self.assertEqual(n,4)
        self.assertAlmostEqual(obj.item(),4.)
        np.testing.assert_allclose(net.messages.weight.detach().flatten().numpy(),[0.,0.,-.175])

if __name__=='__main__':main()
