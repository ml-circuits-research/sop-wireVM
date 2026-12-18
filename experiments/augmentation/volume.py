"""Count training inputs, exposure and actual supervised decisions for a matched run."""
from collections import Counter
import json
import os
from pathlib import Path

import numpy as np

from bank import require, sha
from recipes import DEST, batches
from train import source


def normalized(text):
    return ' '.join(text.casefold().split())


def volume(folder):
    frozen=json.loads((folder/'inputs.json').read_bytes())
    require(frozen['purpose']=='training','Only count reviewed training selections')
    for part in ('report.json','groups.jsonl'):
        require(sha(folder/part)==frozen[part],'Selection changed')
    info,menu=source('typed')
    stamps=json.loads((DEST/'typed/menu.json').read_bytes())['stamps']
    texts=set()
    total=Counter()
    for batch in batches('typed',stamps,Counter()):
        for session in batch:
            for r in session:
                if r['split']!='train' or r.get('example')=='context':
                    continue
                texts.add(normalized(r['text']))
                total[r.get('module') or 'common']+=1
    modules=info['modules']
    require(total=={k:v[0] for k,v in modules.items()},'Training recipe counts differ')
    count=sum(total.values())
    presentations=sum(round(m*w) for m,_,w in modules.values())
    archive=DEST/'typed/wire.npz'
    require(sha(archive)==info['arrays']['wire.npz'],'Training labels changed')
    with np.load(archive,allow_pickle=False) as data:
        ids=data['gold']
        keep=~data['dev'].astype(bool)
        actions=ids[keep[ids[:,0]],2]
    stops=int((actions==0).sum())
    require(stops==count==int(keep.sum()),'A full training request needs one ending')
    base=dict(requests=count,utterances=len(texts),endings=stops,calls=len(actions)-stops,
              operations=int(np.unique(actions).size)-1,decisions=len(actions),modules=total)
    totals=frozen['totals']
    extra=totals['target']
    raw=json.loads((folder/'report.json').read_bytes())
    ends=sum(t.get('step_review',{}).get('stop',True) for t in raw['turns'] if t['example']=='target')
    calls=sum(item['calls'] for item in frozen['coverage']['operations'].values())
    groups=[json.loads(line)[0] for line in (folder/'groups.jsonl').read_text().splitlines()]
    targets=[r for g in groups for r in g if r['example']=='target']
    added={normalized(r['text']) for r in targets}
    require(len(targets)==extra and len(added)==frozen['coverage']['utterances']
            and calls+ends==totals['target_decisions_with_stop'],'Training count mismatch')
    owner=Counter(r['source'] for r in targets)
    sim=dict(requests=extra,utterances=len(added),new_utterances=len(added-texts),
             sessions=len(groups),endings=ends,calls=calls,decisions=calls+ends,
             operations=frozen['coverage']['tools'],by_source=owner)
    assigned=round(extra*(presentations-total['common'])/(count-total['common']))
    return dict(base_input=info['dataset'],simulated_input=sha(folder/'inputs.json'),
                data_revision=frozen['revision'],menu_size=len(menu['ops'])-1,
                normalization='casefold and collapse whitespace',base=base,simulation=sim,
                available=dict(requests=count+extra,utterances=len(texts|added),decisions=len(actions)+calls+ends),
                per_pass=dict(total=presentations,original=presentations-assigned,simulated=assigned))


if __name__=='__main__':
    print(json.dumps(volume(Path(os.environ['TRAIN'])),indent=2))
