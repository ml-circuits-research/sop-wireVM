"""Lossless training choices grouped by source, and per-presentation decisions."""
from itertools import groupby
import json
import os
from pathlib import Path

from experiments.e37_planning.export import publish
from streams import sha

HERE = Path(__file__).parent
OUT = Path(os.environ['ND'])


def pack():
    raw = (OUT/'training.json').read_bytes()
    assert sha(raw)==json.loads((HERE/'fit.json').read_text())['ledger']
    packed = []
    for (d,t), items in groupby(json.loads(raw), key=lambda r:r[:2]):
        batch = list(items)
        goals = '|'.join(r[2] for r in batch)
        actions = '|'.join(r[4] for r in batch)
        assert batch==[[d,t,g,'ask' if a else 'answer',a] for g,a in
                       zip(goals.split('|'),actions.split('|'),strict=True)]
        packed.append([d,t,goals,actions])
    return packed


def run():
    header = 'dialogue turn question_dialogue question_turn service arm alternative reversed target projected field failure deliveries proof_hash correct efficient redundant missed circular mismatch refused'.split()
    manifests = {}
    for split in ('train','dev','test'):
        if split=='train':
            columns, ledger = 'dialogue turn goals actions'.split(),pack()
        else:
            raw = (OUT/(split+'-ledger.json')).read_bytes()
            assert sha(raw)==json.loads((HERE/'results.json').read_text())[split]['ledger']
            columns, ledger = header, json.loads(raw)
        digest = publish('toolVSS/conditional-navigation-'+split+'-v1',columns,ledger)
        manifests[split] = dict(rows=len(ledger),manifest=digest)
    (HERE/'manifests.json').write_text(json.dumps(manifests,indent=2)+'\n')
    print(manifests)


if __name__=='__main__':
    run()
