"""Construct training inventories without people. No text rules or model results."""
from pathlib import Path
import csv, gzip, json, hashlib
from collections import Counter
from metrics import ROOT,read,sha

dest=ROOT/'inventory'
base=Path('../sop-llm-dataset/dataset/assistant/editor-context-v1')


def prepare():
    meta=read(base/'edition.json')
    assert meta['donors']==sha(ROOT/'donors.jsonl')
    assert sha(base/'assignments.csv.gz')==meta['inputs']['assignments.csv.gz']
    dest.mkdir(exist_ok=False)
    kinds=Counter()
    with (dest/'donors.jsonl').open('xb') as out:
        with (ROOT/'donors.jsonl').open('rb') as f:
            for line in f:
                r=json.loads(line)
                assert r['split']=='train' and r['turn']=='0'
                kind,=[a for a in r['calls'].split() if a.startswith('kind=$kind.')]
                if kind=='kind=$kind.person':
                    continue
                kinds[kind]+=1
                out.write(line)
    stats=Counter()
    outputs=[gzip.open(dest/f'sessions-{k}.gz','xb',compresslevel=2) for k in range(8)]
    try:
        with gzip.open(ROOT/'train.jsonl.gz','rb') as f,gzip.open(base/'assignments.csv.gz','rt') as manifest:
            for raw,r in zip(f,csv.DictReader(manifest),strict=True):
                if r['status'] in ('long','catalogue','alternate') or b'tool.dialog-resolve ' not in raw:
                    continue
                group=json.loads(raw)
                assert all(x['session']==r['session'] and x['source']==r['source'] and
                           x['split']=='train' for x in group)
                n=sum(x['example']!='context' for x in group)
                assert n==int(r['supervised'])
                k=stats['eligible']%len(outputs)
                outputs[k].write(raw)
                stats['eligible']+=1
                stats['requests']+=n
                stats[r['status']]+=1
    finally:
        for f in outputs:f.close()
    print(kinds,stats)


if __name__=='__main__':
    prepare()
