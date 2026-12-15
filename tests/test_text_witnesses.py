import gzip
import json
from pathlib import Path
import unittest

from wirevm.tools.text_witnesses import Memory, coordinates


class Witnesses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1]/'readings/dialogue-rvss.jsonl.gz'
        with gzip.open(path, 'rt') as f:
            cls.sop = {r['text']:r['sop'] for r in map(json.loads, f)}

    def test_repeated_references_remain_separate(self):
        context = Memory()
        msg = 'The museum is in Rome.'
        context.add(0,msg,self.sop[msg],0)
        context.add(1,'Hi!',self.sop['Hi!'],1)
        context.add(2,msg,self.sop[msg],0)
        first, second = context.matches('Rome')
        self.assertEqual(context.witness(*first,0), (0,17,21,'Rome'))
        self.assertEqual(context.witness(*second,2), (2,17,21,'Rome'))
        with self.assertRaises(ValueError):
            context.witness(*second,0)
        with self.assertRaises(ValueError):
            context.witness(first[0],second[1],2)
        self.assertEqual(context.matches('Rom'),[])
        self.assertEqual(context.matches('rome'),[])
        self.assertEqual(context.matches('Rome.Hi'),[])
        self.assertEqual(context.matches(None),[])
        self.assertEqual(context.matrix()[5,-1],1)

    def test_no_unreadable_sources(self):
        mem=Memory()
        mem.add(2,'filler',None,0)
        self.assertEqual(mem.length,0)
        self.assertEqual(mem.matches('filler'),[])

    def test_categorical_fields_are_excluded(self):
        fields = [dict(name='label',description='public name',is_categorical=False),
                  dict(name='locked',description='flag',is_categorical=True)]
        intent = dict(name='op',required_slots=['label'],optional_slots={'locked':False},
                      is_transactional=False,description='test')
        methods,queries = coordinates([dict(service_name='s',slots=fields,intents=[intent])])
        self.assertEqual(methods,{('s','op'):{'label':0}})
        self.assertEqual(queries.shape,(1,3))

    def test_valid_addresses_and_marginal_loss(self):
        import torch
        from wirevm.tools.address_model import AddressModel, marginal, select
        model=AddressModel().eval()
        mem=Memory()
        for i in range(2):
            mem.add(i,'Hi!',self.sop['Hi!'],i)
        x=torch.as_tensor(mem.matrix())[None,:,:]
        with torch.no_grad():
            scores=model(x,torch.tensor([[5]]),torch.tensor([2]))
        self.assertEqual(scores.shape,(1,5))
        self.assertEqual(scores[0,2].item(),-1.e9)
        self.assertEqual(scores[0,3].item(),-1.e9)
        self.assertTrue(torch.allclose(marginal(torch.zeros(1,5),torch.tensor([[[0,0],[1,1]]]),2),
                                       torch.tensor(2.5).log()))
        self.assertEqual(select(torch.zeros(1,5),2).tolist(),[[-1,-1]])
        self.assertEqual(select(torch.tensor([[0.,0.,0.,0.,8.]]),2).tolist(),[[1,1]])


if __name__=='__main__':
    unittest.main()
