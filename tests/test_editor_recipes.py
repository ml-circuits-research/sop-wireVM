"""Public recipe reader and three counterexamples that must fail at replay."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
DATA=Path(os.getenv('SOP_LLM_DATASET',ROOT.parent/'sop-llm-dataset'))/'dataset/assistant/editor-circuits-v1'


class EditorRecipes(unittest.TestCase):
    def run_code(self,code):
        env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(ROOT),str(ROOT/'experiments/editor')]))
        subprocess.run([sys.executable,'-c',code],check=True,cwd=ROOT,env=env)

    def test_pins(self):
        self.run_code("""
from shared import specification
from circuits.edition import contracts
spec=specification()
assert contracts()==(spec['edition']['schema'],spec['edition']['menu'])
assert spec['source_counts']['dev.turns']-spec['counts']['dev.turns']==140
assert spec['source_counts']['test.turns']-spec['counts']['test.turns']==125
""")

    @unittest.skipUnless(DATA.is_dir(),'Install the public sop-llm-dataset checkout for integration')
    def test_public_sessions_and_bad_types(self):
        self.run_code("""
from shared import *
from itertools import islice
for split in ('train','dev','test'):
    for group in islice(episodes((split,)),12):
        current=initial_state(group[0])
        for row in group:
            current,_=live_step(current,row)
    for key in ('initial_world','syntax','calls'):
        r=group[0].copy()
        r[key]=r[key].replace(r[key].split()[1],'unknown.invalid',1)
        try:live_step(initial_state(r),r)
        except (Refused,ValueError):continue
        raise AssertionError('Accepted unknown type in '+key)
""")

    def test_lineage_and_runtime_selection(self):
        self.run_code("""
import os
from circuits.lineage import attributes,verify
from shared import *
for mode in ('wireVSS','toolVSS','toolLLM'):
    m=attributes(mode,3,1)
    assert verify(mode,m)['stream']==specification()['edition']['stream']
    try:verify(mode,dict(m,dataset='incorrect'))
    except ValueError:pass
    else:raise AssertionError('Stale dataset allowed')
assert not [p for p in HERE.rglob('*') if p.suffix in ('.py','.mjs','.sh') and 'WIREVM_EDITOR_' in p.read_text()]
""")

    def test_historical_artifacts(self):
        import hashlib,json,zipfile
        def digest(raw):
            return hashlib.sha256(raw).hexdigest()
        records=json.loads((ROOT/'experiments/editor/circuits/releases.json').read_text())['releases']
        self.assertEqual({r['release'] for r in records},
                         {str(p.relative_to(ROOT)) for p in (ROOT/'models/editor').rglob('release.json')})
        for r in records:
            path=ROOT/r['release']
            self.assertEqual(digest(path.read_bytes()),r['release_sha256'])
            self.assertEqual(digest((ROOT/r['source_specification']).read_bytes()),r['dataset'])
            self.assertTrue(r['matching_manifests'])
            if r['language_model_manifest']:
                self.assertEqual(digest((ROOT/r['language_model_manifest']).read_bytes()),r['language_manifest_sha256'])
            with zipfile.ZipFile(path.parent/'catalog.zip') as bundle:
                cat=json.loads(bundle.read('catalog.json'))
            menu={k:cat[k] for k in ('ops','slots','types','domain') if k in cat}
            self.assertEqual(digest(json.dumps(menu,sort_keys=True,separators=(',',':')).encode()),r['menu_sha256'])
