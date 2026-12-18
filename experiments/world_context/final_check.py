"""One held-out report per architecture for the final retained recipe. No selection."""
import json
import os
import sys
from pathlib import Path
from measure import trial_run, digest, DEST

mode = sys.argv[1]
assert mode in ('wireVSS', 'toolVSS')
root = Path(os.environ['WORKDIR'])/'runs'
trial, = [r for r in json.loads((root/'retained.json').read_bytes()) if r['model']==mode]
assert trial['arm']=='retained' and trial['curve'][-1]['epoch']==5
folder = root/mode/'retained/5'
record = json.loads((folder/'training.json').read_bytes())
assert record['archive']==trial['curve'][-1]['archive']
assert record['variant']=='twice' and record['model']==mode
config = dict(variant='twice',dataset=digest(DEST/'typed/menu.json'),
              path=str(folder/'model.zip'),sha256=record['archive'])
trial_run(folder,'test',config,'test',workers=14 if mode=='wireVSS' else 4)
