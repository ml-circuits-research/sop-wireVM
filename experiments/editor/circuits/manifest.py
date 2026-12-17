"""Pin the immutable source separately from the implementation used to replay it."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parents[1]


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def freeze():
    previous=json.loads((HERE/'circuits/previous-effects.json').read_text())
    parent=HERE/'world/dataset.json'
    if checksum(parent)!=previous['edition']:
        raise ValueError('The original outcome check belongs to another source edition')
    source=json.loads(parent.read_text())
    if checksum(HERE/'references/dataset.json')!=source['parent']:
        raise ValueError('Changed source manifest')
    # Each selected WebMeet prompt was a single-turn case. Count these rows
    # at replay as well, so a multi-turn source cannot be removed accidentally.
    refs=json.loads((HERE/'references/dataset.json').read_text())
    weak={k:v for k,v in refs['by_source'].items() if k.startswith('webmeet-')}
    source['source_counts']=dict(source['counts'])
    source['weak_labels']=weak
    for split in ('dev','test'):
        excluded=sum(group[split] for group in weak.values())
        for unit in ('sessions','turns'):
            source['counts'][split+'.'+unit]-=excluded
    paths=['schemas/tools/*.sop','schemas/worlds/editor/*.sop','schemas/wirevm.sop',
           'worlds/editor/*.sop','worlds/editor/*.json','worlds/editor/palette.csv',
           'worlds/k.colours/shards/colours-css.sop','worlds/drawing/catalog.csv','wirevm/tools/drawing_scene.py',
           'tools/session-runtime.mjs','browser/*-profile.mjs',
           'browser/editor*.mjs','browser/sop-world-instance.mjs','browser/tool-contract.mjs',
           'wirevm/tools/editor*.py','wirevm/tools/runtime.py','wirevm/tools/session_client.py',
           'wirevm/tools/role_types.py','experiments/editor/shared.py','experiments/editor/traces.py',
           'experiments/editor/world/pairs.py','experiments/editor/bind.py','experiments/editor/wire_data.py','experiments/editor/gemma_data.py']
    hashes={str(p):checksum(p) for pattern in paths for p in sorted(Path('.').glob(pattern))}
    return dict(source,source_edition=previous['edition'],inputs='active SOP graph and current request',
                limits=json.loads(Path('worlds/editor/limits.json').read_text()),files=hashes)


if __name__=='__main__':
    for name in ('state','effect'):
        subprocess.run(['node',f'tools/{name}-profile.mjs','--check'],check=True)
    path=HERE/'circuits/dataset.json'
    body=json.dumps(freeze(),indent=2,sort_keys=True)+'\n'
    if sys.argv[1:]==['--write']:
        path.write_text(body)
    if body!=path.read_text():
        raise ValueError('Source or implementation changed. Review before regenerating this manifest.')
    print(checksum(path))
