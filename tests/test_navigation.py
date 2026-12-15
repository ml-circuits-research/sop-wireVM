import unittest
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
from wirevm import reading,parse
from wirevm.tools import dialogue_space as space,destinations as goals
try:
    import torch
except ImportError:
    torch=None


class Destinations(unittest.TestCase):
    def test_disagreement_blocks_only_affected_goal(self):
        rows=[dict(name='One',city='Paris',street='X'),dict(name='One',city='Paris',street='Y'),
              dict(name='Two',city='London',street='Z')]
        fields={'name','city','street'}
        for seq in (rows,rows[::-1]):
            src=goals.compatible(seq,[('name',['One'])],fields)
            self.assertEqual(goals.resolve(src,{'city','street'}),{'city':'Paris'})
            self.assertEqual(goals.resolve([src[0],dict(name='One')],{'city'}),{})
            self.assertEqual(goals.resolve([],fields),{})
        self.assertEqual(goals.compatible(rows,[('name',['NoMatch'])],fields),[])

    def test_vsa_binding(self):
        a=goals.code('role','r')
        b=goals.code('literal','v')
        np.testing.assert_array_equal(a*a*b,b)
        x=goals.sketch(['v'],[('r','v')],True)
        y=goals.sketch(['v'],[('r','v')],False)
        np.testing.assert_array_equal(x[:goals.WIDTH],y[:goals.WIDTH])
        self.assertFalse(np.array_equal(x[goals.WIDTH:],y[goals.WIDTH:]))


class Locations(unittest.TestCase):
    def test_offsets_and_links(self):
        t='Ada went to Rome.'
        sop,=reading.Readings('rvss').read([t])
        self.assertTrue(sop)
        doc,spans=space.encode([(2,t,sop)],{})
        self.assertEqual(space.quote('  '+t,spans,3,3),('Rome',(14,18)))
        self.assertGreater(np.count_nonzero(doc[:,5::2]),0)
        with self.assertRaises(ValueError):
            space.quote(t,spans,1,6)
        self.assertNotIn(0,space.edges(['Ada','Ada'],sop))

    def test_unknown_words_dont_collapse(self):
        vocab={}
        x,_=space.encode([(0,'X012343 x012344 X012343',None)],vocab)
        self.assertEqual(x[:,1].tolist(),[1,2,1])
        self.assertFalse(x[:,3:].any())


@unittest.skipUnless(torch is not None,'requires torch')
class Evidence(unittest.TestCase):
    def test_model_causality(self):
        from wirevm.tools.evidence_map import EvidenceMap,best_span
        torch.manual_seed(80)
        model=EvidenceMap(width=8,depth=2).eval()
        x=torch.zeros(1,5,space.WIDTH,dtype=torch.int32)
        x[0,:,0]=torch.arange(1,6)
        qs=torch.stack([x,x.flip(1)],dim=1)
        for history in (False,True):
            for structure in (False,True):
                a,b,c=model(x,qs,history,structure)
                u,v,w=model(x,qs[:,:1],history,structure)
                for f,g in [(a[:,:1],u),(b[:,:1],v),(c[:,:,:1],w)]:
                    torch.testing.assert_close(f,g)
                start,end=best_span(b)
                self.assertTrue((start<=end).all())

    def test_document_proof_and_abstention(self):
        from wirevm.toolvss import Surfaces
        from wirevm.tools.passages import DocumentSession
        from wirevm.tools.evidence_map import EvidenceMap
        r=reading.Readings('rvss')
        model=EvidenceMap(width=8).eval()
        def forced(memory,q,*args):
            a=torch.zeros(1,q.shape[1],5)
            a[...,0]=1
            b=torch.zeros(1,q.shape[1],memory.shape[1],2)
            b[:,:,-1,:]=1
            return a,b,None
        model.forward=forced
        surfaces=Surfaces(None,r)
        surfaces.net=Mock()
        surfaces.net.decode.return_value=['Rome.']
        bot=SimpleNamespace(reader=r,surfaces=surfaces,kb={'certified':surfaces})
        session=DocumentSession(bot,model,'Ada went to Rome.')
        result=session.ask('Where did Ada go?')
        self.assertEqual(result['text'],'Rome.')
        self.assertTrue(parse(result['circuits'][0]))
        self.assertEqual(result['source']['start'],12)
        self.assertEqual([v.type for v in session.calls],['tool.consult','tool.remind','tool.say','tool.halt'])
        self.assertNotIn('source_matcher',bot.kb)
        surfaces.net.decode.return_value=['Ada.']
        self.assertEqual(session.ask('Where did Ada go?')['status'],'abstained')
        self.assertFalse(session.calls)
        self.assertNotIn('u3',session.history)
