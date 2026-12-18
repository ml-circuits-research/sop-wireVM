"""Bind approved simulation sources to a train-only, reproducible A/B input."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

from bank import CURATE, AugmentationBank, cpu_layout, require, sha
import sys
sys.path.insert(0,str(CURATE))
from curate import curate, digest
from wirevm.sop import parse


def coverage(path, catalog):
    ops={op:[] for op in catalog['ops'][1:]}
    forms=set()
    utterances=set()
    for raw in path.read_text().splitlines():
        for rows in json.loads(raw):
            for row in rows:
                require(row['split']=='train','Non-training session in simulation input')
                if row['example']!='target':continue
                words=" ".join(row['text'].casefold().split())
                full=tuple(w.type for w in parse(row['calls']))
                program=tuple(op for i,op in enumerate(full) if i in row.get('learn_steps',range(len(full))))
                require(program,'Missing program')
                forms.add(program)
                utterances.add(words)
                for op in program:
                    ops[op].append((row['session'],row['turn'],words,program,row['calls']))
    report={}
    for op,items in ops.items():
        report[op]=dict(calls=len(items),sessions=len({x[0] for x in items}),
                        requests=len({x[:2] for x in items}),utterances=len({x[2] for x in items}),
                        sequences=len({x[3] for x in items}),programs=len({x[4] for x in items}))
    return dict(utterances=len(utterances),sequences=len(forms),tools=sum(map(bool,ops.values())),operations=report)


def training_source(info):
    # Only goal draws declared for training. The five paired objectives and
    # independent transfer user must remain outside both arms even with votes.
    require(info.get("seed") and info["seed"] != "pilot", "Calibration seed is not trainable")
    require(info.get("design") in (None, "varied", "observed", "board"),
            "Unapproved or evaluation-only goal generator")
    require(info.get("purpose", "training")=="training", "Wrong edition purpose")
    return dict(seed=info["seed"], design=info.get("design"), purpose="training")


def freeze(repo, names, out, evaluation=False):
    src=repo/'dataset/assistant'
    editions=[src/name for name in names]
    reviews=[src/'simulated-reviews-v1'/name for name in names]
    revision=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
    votes, step_reviews=[], []
    sources={}
    for name,module,folder in zip(names,editions,reviews,strict=True):
        require(module.parent==src and module.name.startswith('simulated-conversation-'),'Expected simulation edition')
        require(name not in sources, 'Repeated source edition')
        edition=json.loads((module/'edition.json').read_text())
        if evaluation:
            require(edition.get('design')=='transfer' and edition.get('purpose')=='evaluation',
                    'Expected a reserved transfer edition')
            sources[name]=dict(seed=edition['seed'],design=edition['design'],purpose=edition['purpose'])
        else:
            sources[name]=training_source(edition)
        vote=folder/'verdicts.csv.gz'
        info=json.loads((folder/'review.json').read_text())
        require(info['source']==name and info['manifest']==sha(module/'manifest.csv') and
                info['sha256']==digest(gzip.decompress(vote.read_bytes())),'Unbound review')
        for root in (folder,module):
            changes=subprocess.check_output(['git','-C',str(repo),'status','--porcelain','--',str(root.resolve())])
            require(not changes,'Commit the reviewed source and votes before freezing')
        votes.append(vote)
        if (folder/"step_reviews.csv").exists():
            require(not evaluation,"Call annotations must never modify transfer scores")
            step_reviews.append(folder/"step_reviews.csv")
    out.mkdir(parents=True,exist_ok=True)
    args=SimpleNamespace(module=editions,verdicts=votes,step_reviews=step_reviews,judge=['codex-review'],audit_only=False,evaluation=evaluation)
    groups=out/'groups.jsonl'
    report=out/'report.json'
    config=out/'inputs.json'
    require(not config.exists(),'Use the existing immutable selection or a different directory')
    with groups.open('w') as stream:
        data=curate(args,stream)
    report.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    variant='twice'
    frozen=dict(variant=variant,revision=revision,modules=names,totals=data['totals'],reasons=data['reasons'])
    if evaluation:
        frozen.update(purpose="evaluation",evaluation_sources=sources)
    else:
        base=cpu_layout(variant)
        bank=AugmentationBank(base,groups,report)
        frozen.update(purpose="training",training_sources=sources,coverage=coverage(groups,base.menu),encoder=bank.metadata)
    frozen.update({f.name:sha(f) for f in (groups,report)})
    config.write_text(json.dumps(frozen,indent=2)+'\n')
    print(data['totals'],{k:v for k,v in frozen.get('coverage',{}).items() if k!='operations'})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('names',nargs='+')
    p.add_argument('--repo',type=Path,default=Path('../sop-llm-dataset'))
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--evaluation',action='store_true')
    args=p.parse_args()
    freeze(args.repo,args.names,args.out,args.evaluation)
