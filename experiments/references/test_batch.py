"""Run from the same CPU environment as the comparison data loader."""
import unittest
import torch
from wire_fit import exact_requests

class RequestStatistics(unittest.TestCase):
    def test_counts_noncontiguous_decision_rows_in_a_large_batch(self):
        types=torch.zeros((256,20),dtype=torch.long)
        rows=torch.arange(256).repeat_interleave(3)
        hit=torch.ones(len(rows),dtype=torch.bool)
        self.assertEqual(exact_requests(types,rows,hit).item(),256)
        hit[255*3:]=False
        hit[3*19]=False
        self.assertEqual(exact_requests(types,rows,hit).item(),254)
    def test_single_request(self):
        self.assertEqual(exact_requests(torch.zeros((1,40)),torch.tensor([0,0]),torch.tensor([False,True])).item(),0)

if __name__=='__main__':unittest.main()
