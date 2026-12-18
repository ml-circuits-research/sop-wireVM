"""Prepare the untouched multipart test split and audit both starting-state conditions."""
from collections import Counter
from pathlib import Path
import csv
import json
import os
import sys

root = Path(os.environ['WORKDIR'])
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'multipart'))
from preflight import groups
from generate import digest, checked


def prepare():
    folder = Path('../sop-llm-dataset/dataset/assistant/editor-multipart-v1')
    edition = json.loads((folder/'edition.json').read_bytes())
    checked(edition['manifest_sha256']==digest((folder/'manifest.csv').read_bytes()),'Manifest changed')
    seqs = list(groups(folder,edition,'test'))
    held = {g[-1]['session'] for g in seqs}
    for part in ('train','dev'):
        checked(held.isdisjoint(g[-1]['session'] for g in groups(folder,edition,part)), 'Conflated splits')
    checked(len(held)==len(seqs)==54,'Incomplete test')
    raw = json.dumps(seqs).encode()
    path = root/'multi-test.json'
    if path.exists():
        checked(path.read_bytes()==raw,'Different test inputs')
    else:
        path.write_bytes(raw)
    return digest(raw),Counter(g[-1]['category'] for g in seqs)


def report(steps=False):
    inputs,counts = prepare()
    counts['all'] = sum(counts.values())
    with (here/'results/probes.csv').open() as f:
        archives = {(r['model'],r['arm']):r['archive'] for r in csv.DictReader(f)}
    arms = ['released','original','retained']
    if steps:
        arms.append('steps')
        with (here/'results/setup-dev.csv').open() as f:
            for r in csv.DictReader(f):
                k = r['model'],r['arm']
                checked(archives.setdefault(k,r['archive'])==r['archive'],'Inconsistent model hash')
    rows = []
    for model in ('toolVSS','wireVSS'):
        for arm in arms:
            trial = json.loads((root/f'multipart-test-{model}-{arm}.json').read_bytes())
            checked((trial['inputs'],trial['model'],trial['arm'],trial['archive'])==
                    (inputs,model,arm,archives[model,arm]), 'Split or checkpoint mismatch')
            scores = trial['scores']
            checked({k:s['total'] for k,s in scores.items()}==counts,'Wrong categories')
            for key in scores['all']:
                checked(sum(s[key] for k,s in scores.items() if k!='all')==scores['all'][key],
                        'Inconsistent totals')
            for category,score in scores.items():
                checked(0<=score['complete']<=min(score['own'],score['contextOK'])<=score['total'] and
                        0<=score['both']<=min(score['restored'],score['own']), 'Bad paired counts')
                rows.append(dict(model=model,arm=arm,category=category,**score,
                                 archive=trial['archive'],inputs=inputs))
    with (here/'results/multipart-test.csv').open('w') as f:
        w = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    if '--prepare' in sys.argv:
        print(prepare())
    else:
        report('--steps' in sys.argv)
