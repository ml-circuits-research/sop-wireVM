"""An alternate catalog for the reference release. Neural weights remain byte-identical."""
import json,os,shutil,zipfile
from pathlib import Path
from hashlib import sha256
from distribute import WORK,SPEC,REFERENCES,archive,packed,fingerprint
from wirevm.tools.role_types import from_wordnet


def package():
    source=Path(os.getenv('WIREVM_WORDNET','../sop-knowledge-worlds/sources/wordnet/raw/wordnet31'))
    types=from_wordnet(source)
    license_text=(source/'LICENSE').read_bytes()
    assert sha256(license_text).hexdigest()=='7731175a77952e259390b496fab905e57118b8d19ad3a8383c67eee724ff443f'
    base=WORK/'dist'
    release=json.loads((base/'release.json').read_text())
    assert release['dataset']==fingerprint()
    dest=WORK/'typed'
    dest.mkdir(exist_ok=True)
    for name,info in release['archives'].items():
        src=base/info['name']
        assert sha256(src.read_bytes()).hexdigest()==info['sha256']
        if name!='catalog':shutil.copyfile(src,dest/src.name)
    with zipfile.ZipFile(base/'catalog.zip') as f:
        catalog=json.loads(f.read('catalog.json'))
    catalog['book']['talk-role-types']=dict(sorted(types.items()))
    destfile=dest/'catalog.zip'
    archive(destfile,{'catalog.json':packed(catalog),'WordNet-LICENSE.txt':license_text})
    release['archives']['catalog'].update(bytes=destfile.stat().st_size,sha256=sha256(destfile.read_bytes()).hexdigest())
    release['wordnet']=dict(entries=len(types),version='3.1',notice='WordNet-LICENSE.txt')
    (dest/'release.json').write_text(json.dumps(release,indent=2)+'\n')


if __name__=='__main__':
    assert REFERENCES
    package()
