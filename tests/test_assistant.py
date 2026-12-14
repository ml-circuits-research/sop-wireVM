import tempfile
from pathlib import Path
import unittest
import zipfile
import numpy as np
try:
    import torch
except ImportError:
    torch = None


def turn(role, *sentences):
    return dict(role=role, circuits=list(sentences))


@unittest.skipUnless(torch, 'needs PyTorch')
class AssistantTests(unittest.TestCase):
    def setUp(self):
        from wirevm import assistant
        self.a = assistant
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        slot = dict(many=True, required=True, kinds=['string'], options=[], targets=[])
        self.schema = {'types':{'t':{'slots':{'x':slot}}}}
        self.sem = self.path/'semantics.npz'
        np.savez_compressed(self.sem, words=['one'], vectors=np.ones((1,300)))
        self.codec = assistant.Codec(self.schema, {'one':1000}, self.sem)
        self.net = assistant.Assistant(64,1).to(assistant.DEVICE).eval()

    def test_copy_address_and_unavailable_target(self):
        seq = [turn('user','@a t x="zero" x="new"'),
               turn('assistant','@b t x="new" x="next" x="one"'),
               turn('user','@c t x="next"')]
        (x, labels), = self.codec.chunks(seq)
        index, ids, src = labels[0]
        self.assertEqual(index,4)
        self.assertEqual(src,[-1,-1,1,-1,-1,-1,-1,-1])
        self.assertEqual([self.codec.symbols[i] for i in ids[2::2]],
                         [('copy',1),self.a.UNKNOWN,('str','one')])
        self.assertTrue(torch.isfinite(self.net.objective(self.a.pack_batch([(x, labels)]),self.codec.book)))

    def test_prefix_causality_and_long_windows(self):
        seq = [turn('user','@a t x="one"'),turn('assistant','@a t x="two"')]
        x, labels = next(self.codec.chunks(seq))
        y, _ = next(self.codec.chunks([seq[0],turn('assistant','@a t x="other"')]))
        h = self.net.encode(torch.tensor(np.stack([x,y]), device=self.a.DEVICE).float())
        end = labels[0][0]+1
        torch.testing.assert_close(h[0,:end], h[1,:end])
        self.assertFalse(torch.equal(h[0,end],h[1,end]))
        seq *= 63
        all_chunks = list(self.codec.chunks(seq))
        self.assertEqual(sum(len(y) for x,y in all_chunks),63*3)
        self.assertTrue(all(len(x)<=self.a.CONTEXT for x,_ in all_chunks))
        last = len(list(self.codec.rows(seq[:-1])))
        self.assertEqual(sum(len(y) for x,y in self.codec.chunks(seq,score_from=last)),3)

    def test_distribution_round_trip_and_checksums(self):
        from wirevm import archive, distribution
        archive.pack(self.path/'assistant.zip', self.net, int8=True, width=64, layers=1,
                     architecture='assistant-v1',schema=self.schema,vocab=self.codec.vocab,epoch=2)
        (self.path/'decodeNL.zip').write_bytes(b'dummy')
        out = self.path/'all.zip'
        distribution.build(self.path,out)
        with distribution.directory(out) as root:
            codec, _, epoch = self.a.load(root)
            self.assertEqual(epoch,2)
            torch.testing.assert_close(codec.book,self.codec.book)
        with zipfile.ZipFile(out) as src, zipfile.ZipFile(self.path/'bad.zip','w') as dest:
            for name in src.namelist():
                dest.writestr(name,b'changed' if name=='decodeNL.zip' else src.read(name))
        with self.assertRaisesRegex(ValueError,'checksum'), distribution.directory(self.path/'bad.zip'):
            self.fail('accepted corrupted component')

    def test_copy_policy_uses_only_available_past(self):
        ts = [turn('user','@a t x="first"'),
              turn('assistant','@b t x="first" x="later"'),
              turn('user','@c t x="later"')]
        policy = self.a.copy_candidates([ts],{'first':1,'later':1},.8)
        self.assertEqual(policy,['first'])
        self.codec.copy_values = set(policy)
        self.assertFalse(self.codec.prefer_copy('one'))
        self.assertTrue(self.codec.prefer_copy('never-seen'))

    def test_input_smoothing_changes_only_summary_features(self):
        from wirevm import anchors
        self.codec.weights = {'one':1.}
        self.codec.meaning = lambda text: np.ones(384,dtype='f')/np.sqrt(384)
        self.codec.small.atom('meaning')
        before = self.codec.end_user(['one'])
        bank = np.stack([before[self.a.DIM:]]*5)
        bank[:,0:100] *= -1
        path = self.path/'anchors.npz'
        anchors.save(path,bank,.72)
        anchors.load(self.codec,path)
        after = self.codec.end_user(['one'])
        np.testing.assert_equal(before[:self.a.DIM],after[:self.a.DIM])
        self.assertFalse(np.allclose(before,after))
        for lo,hi in [(self.a.DIM,self.a.DIM+300),(self.a.DIM+300,len(after))]:
            self.assertAlmostEqual(float(np.linalg.norm(before[lo:hi])),
                                   float(np.linalg.norm(after[lo:hi])),places=3)

    def test_pure_vsa_has_no_pretrained_input_or_archive_dependency(self):
        from wirevm import archive, distribution
        codec = self.a.Codec(self.schema, self.codec.vocab, None)
        seq = [turn('user','@a t x="one"'),turn('assistant','@b t x="one"')]
        (x, _), = codec.chunks(seq)
        self.assertEqual(x.shape[-1],self.a.DIM+self.a.ATOM_DIM)
        self.assertIsNone(codec.semantic)
        with self.assertRaises(ValueError):
            self.a.Codec(self.schema,self.codec.vocab,None,meaning=lambda s: s)
        model = self.a.Assistant(64,1,pure=True)
        archive.pack(self.path/'assistant.zip',model,int8=True,width=64,layers=1,schema=self.schema,
                     architecture='assistant-v1',vocab=self.codec.vocab,epoch=1,pure=True)
        (self.path/'decodeNL.zip').write_bytes(b'dummy')
        bundle = self.path/'pure.zip'
        meta=distribution.build(self.path,bundle)
        self.assertEqual(set(meta['sha256']),{'assistant.zip','decodeNL.zip'})
        with distribution.directory(bundle) as root:
            restored,net,_=self.a.load(root)
            self.assertEqual(net.proj.in_features,x.shape[-1])
            self.assertIsNone(restored.semantic)
            self.assertIsNone(restored.meaning)
            self.assertTrue(torch.isfinite(net.objective(self.a.pack_batch(list(restored.chunks(seq))),restored.book)))

    def test_stream_preserves_splits_and_counts_targets_once(self):
        from unittest.mock import patch
        from wirevm.stream import Stream,convert
        from wirevm import corpus
        self.assertEqual([t['role'] for t in convert([turn('speaker1'),turn('speaker2'),turn('speaker1')])],
                         ['user','assistant','user'])
        self.assertEqual(convert([turn('')])[0]['role'],'assistant')
        with patch.object(corpus,'ROOT',self.path):
            corpus.save('part',[
                ('one','train',0,'speaker1',0,'one','@t t x="one"'),
                ('one','train',1,'speaker2',0,'one','@t t x="one"'),
                ('two','train',0,'',0,'bad',''),
                ('three','test',0,'',0,'one','@t t x="one"'),
                ('four','train',0,'',0,'one','@t t x="one"')
            ],dict(source='unit'))
            data=list(Stream(['part'],self.schema,self.codec.vocab,1,3,0))
            self.assertEqual(data[-1][1],dict(items=2,words=3,incomplete=1))
            self.assertEqual(sum(len(b[1]) for _,_,b in data if b is not None),6)
            self.assertTrue(all(b[0].device.type=='cpu' for _,_,b in data if b is not None))
