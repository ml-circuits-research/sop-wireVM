"""Publish a new fingerprint only when independently rerun checks agree."""
from recipes import *
from shared import require_fit_checks
from shutil import copyfile
names='migration-effects runtime-contracts runtime-parity sessions semantic-check runtime-inputs'.split()
base=HERE.parent/'editor/circuits'
for key in names:
    name=key+'.json'
    old=json.loads((base/name).read_text())
    result=json.loads((WORK/name).read_text())
    assert result['dataset']==fingerprint()
    for k in ('dataset','seconds'):
        old.pop(k,None)
        result.pop(k,None)
    if old!=result:raise ValueError('Review changed effects before training '+name)
for key in names:copyfile(WORK/(key+'.json'),base/(key+'.json'))
require_fit_checks()
