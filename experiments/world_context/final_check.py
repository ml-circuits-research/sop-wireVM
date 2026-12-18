"""One held-out report per architecture for the final retained recipe. No selection."""
import json
import os
import sys
from pathlib import Path
from measure import trial_run, digest, DEST

mode = sys.argv[1]
assert mode in ('wireVSS', 'toolVSS')
arm = sys.argv[2] if len(sys.argv)>2 else 'retained'
assert arm in ('steps','retained','growth','referents','short-returns','mixed-returns','single-language','joint-language')
root = Path(os.environ['WORKDIR'])/'runs'
job = 'returns' if arm.endswith('-returns') else 'language' if arm.endswith('-language') else arm
trial, = [r for r in json.loads((root/(job+'.json')).read_bytes()) if r['model']==mode and r['arm']==arm]
assert trial['arm']==arm and trial['curve'][-1]['epoch']==5
folder = root/mode/arm/'5'
record = json.loads((folder/'training.json').read_bytes())
assert record['archive']==trial['curve'][-1]['archive']
assert record['variant']=='twice' and record['model']==mode
config = dict(variant='twice',dataset=digest(DEST/'typed/menu.json'),
              path=str(folder/'model.zip'),sha256=record['archive'])
workers=int(os.getenv('EVALUATORS',14 if mode=='wireVSS' else 4))
assert workers>0
trial_run(folder,'test',config,'test',workers=workers)
