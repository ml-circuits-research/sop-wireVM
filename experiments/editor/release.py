"""Release only a verified set of archives. Training and reader caches stay local."""
from pathlib import Path
import json
from hashlib import sha256
from circuits.lineage import packaged
from shared import WORK,HERE,fingerprint,V2,LIMITS

root=WORK/'dist'
def info(path):
    return dict(name=path.name,bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())

release=dict(limits=LIMITS,dataset=fingerprint(),archives={'catalog':info(root/'catalog.zip')})
for mode in ('toolVSS','wireVSS'):
    info_for_model=packaged(mode)
    epoch=info_for_model['selected']
    fit=json.loads((WORK/(mode+'-fit.json')).read_text())
    release['archives'][mode]=dict(**info(root/(mode+'.zip')),epoch=epoch,lineage=info_for_model,parameters=fit[-1]['parameters'])
(root/'release.json').write_text(json.dumps(release,indent=2)+'\n')
