import unittest
from types import SimpleNamespace

import torch
from wirevm.tools.read_policy import select_read, ReadPolicy


class TestReadPolicy(unittest.TestCase):
    def menu(self, transaction=False,complete=True):
        contract = SimpleNamespace(transactional=transaction)
        decision = SimpleNamespace(projection=SimpleNamespace(contract=contract),complete=complete)
        return SimpleNamespace(decisions=(decision,))

    def test_read_competes_with_wait(self):
        menu = self.menu()
        for probabilities in ([.25,.15,.60],[.01,.51,.48],[.25,.25,.5]):
            self.assertIsNone(select_read(menu,torch.tensor(probabilities).log()))
        self.assertIs(select_read(menu,torch.tensor([.1,.2,.7]).log()),menu.decisions[0])

    def test_never_downgrade_transaction_to_another_proposal(self):
        a = self.menu(True)
        b = self.menu()
        menu = SimpleNamespace(decisions=a.decisions+b.decisions)
        self.assertIsNone(select_read(menu,torch.tensor([-10.,-10.,10.,5.])))
        self.assertIsNone(select_read(self.menu(complete=False),torch.tensor([-10.,-10.,10.])))

    def test_bad_evidence_and_hidden_history(self):
        for value in (float('inf'),float('nan'),-float('inf')):
            self.assertIsNone(select_read(self.menu(),torch.tensor([0.,0.,value])))
        with self.assertRaises(ValueError):
            ReadPolicy(None,None,None,None).propose([('x',None,None),('shown',None,None),('y',None,None)])
