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
