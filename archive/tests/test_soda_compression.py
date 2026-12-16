from pathlib import Path
from unittest.mock import patch
import gzip
import tempfile
import unittest
from wirevm import corpus

class SODACompression(unittest.TestCase):
    def test_compressed_equivalence_and_digest(self):
        for name in ('scale-soda-9999', 'simple-everyday-v1', 'knowledge-objects-v1', 'knowledge-wiki-v1', 'knowledge-humor-v1', 'knowledge-dialog-v1', 'skills-roles-v1', 'scene-travel-v1', 'facts-science-v1', 'enwiki-nature-v1', 'breadth-culture-v1', 'breadth-food-rvss-v2', 'commons-isa-v1'):
            with self.subTest(name=name):
                self.check_dataset(name)

    def check_dataset(self,name):
        with tempfile.TemporaryDirectory() as tmp, patch.object(corpus,'ROOT',Path(tmp)/'code/dataset'), \
             patch.dict('os.environ',{'SOP_LLM_DATASET':str(Path(tmp)/'external')}):
            data=[('demo','train',0,'user',0,'café','')]
            corpus.save(name,data,dict(reader='test'))
            expected=list(corpus.load(name))
            dest=corpus.compressed_folder(name)
            dest.mkdir(parents=True)
            for f in corpus.folder(name).glob('*.csv'):
                (dest/(f.name+'.gz')).write_bytes(gzip.compress(f.read_bytes()))
                if f.name!='manifest.csv':f.unlink()
            self.assertEqual(list(corpus.load(name)),expected)
            part=next(dest.glob('part-*.csv.gz'))
            part.write_bytes(gzip.compress(b'wrong'))
            with self.assertRaises(ValueError):list(corpus.load(name))
            (dest/'manifest.csv.gz').write_bytes(gzip.compress(b'changed'))
            with self.assertRaises(ValueError):list(corpus.load(name))
