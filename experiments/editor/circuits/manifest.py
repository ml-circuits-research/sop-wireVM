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
    source=json.loads((HERE/'circuits/source.json').read_text())
    source['counts']=dict(source['source_counts'])
    weak=source['weak_labels']
    for split in ('dev','test'):
        excluded=sum(group[split] for group in weak.values())
        for unit in ('sessions','turns'):
            source['counts'][split+'.'+unit]-=excluded
    paths=['schemas/tools/*.sop','schemas/worlds/editor/*.sop','schemas/wirevm.sop',
           'worlds/editor/*.sop','worlds/editor/*.json','worlds/editor/palette.csv',
           'worlds/k.colours/shards/colours-css.sop','worlds/drawing/catalog.csv','worlds/drawing/receipts.json','wirevm/tools/drawing.py','wirevm/tools/drawing_scene.py',
           'tools/session-runtime.mjs','browser/*-profile.mjs',
           'browser/editor*.mjs','browser/policy-contract.mjs','browser/sop-world-instance.mjs','browser/tool-contract.mjs',
           'wirevm/tools/editor*.py','wirevm/tools/runtime.py','wirevm/tools/session_client.py',
           'wirevm/tools/role_types.py','wirevm/tools/conversation.py','worlds/k.words/roles/roles.tsv.gz',
           'worlds/k.words/roles/source.sha256','worlds/k.words/roles/categories.sop','experiments/editor/shared.py','experiments/editor/traces.py',
           'experiments/editor/client-*.csv','experiments/editor/requests.csv','experiments/editor/clients.py',
           'experiments/editor/revision_clients.py','experiments/editor/dialogue/scenarios.py',
           'experiments/editor/dialogue/*.csv','experiments/editor/references/sessions.py',
           'experiments/editor/circuits/edition.py','experiments/editor/circuits/manifest.py','experiments/editor/bind.py','experiments/editor/wire_data.py','experiments/editor/gemma_data.py']
    hashes={str(p):checksum(p) for pattern in paths for p in sorted(Path('.').glob(pattern))}
    return dict(source,inputs='active SOP graph and current request',
                limits=json.loads(Path('worlds/editor/limits.json').read_text()),files=hashes)


if __name__=='__main__':
    for name in ('state','effect','gesture'):
        subprocess.run(['node',f'tools/{name}-profile.mjs','--check'],check=True)
    path=HERE/'circuits/dataset.json'
    body=json.dumps(freeze(),indent=2,sort_keys=True)+'\n'
    if sys.argv[1:]==['--write']:
        path.write_text(body)
    if body!=path.read_text():
        raise ValueError('Source or implementation changed. Review before regenerating this manifest.')
    print(checksum(path))
