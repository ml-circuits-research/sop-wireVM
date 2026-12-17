"""Release only a verified set of archives. Training and reader caches stay local."""
from pathlib import Path
import json
from hashlib import sha256
from safetensors import safe_open
from shared import WORK,HERE,fingerprint,V2,LIMITS

root=WORK/'dist' if V2 else Path('models/editor')
def info(path):
    return dict(name=path.name,bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())

release=dict(limits=LIMITS,dataset=fingerprint(),archives={'catalog':info(root/'catalog.zip')})
for mode in ('toolVSS','wireVSS'):
    with safe_open(WORK/(mode+'.safetensors'),framework='pt') as f:
        epoch=int(f.metadata()['epoch'])
        assert f.metadata()['dataset']==fingerprint()
    fit=json.loads((WORK/(mode+'-fit.json')).read_text())
    assert len(fit)==6 and min(fit,key=lambda e:e['dev']['nll'])['epoch']==epoch
    release['archives'][mode]=dict(**info(root/(mode+'.zip')),epoch=epoch,parameters=fit[-1]['parameters'])
    if not V2:
        params=json.loads((root/(mode+'-order.json')).read_text())
        assert params['dataset']==release['dataset']
        release['archives'][mode]['selectionParameters']=sum(map(len,params['weights'].values()))
(root/'release.json').write_text(json.dumps(release,indent=2)+'\n')
