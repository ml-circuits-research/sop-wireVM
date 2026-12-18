"""Audit coverage of existing predictions after selection, without importing user messages."""
from collections import Counter, defaultdict
from hashlib import file_digest
import json
import os
import numpy as np
from pathlib import Path
from recipes import episodes, reserved, supplements, DEST, fingerprint

ROOT=Path(os.environ['R'])/'final-731'


def normalized(text):
    return ' '.join(text.casefold().split())


def features(text, actions):
    creates=sum(a in ('tool.draw-node','tool.draw-shape') for a in actions)
    if creates:
        yield 'create'
        if creates>=2:
            yield 'create multiple'
            if 'tool.draw-arrow' in actions:
                yield 'create multiple with arrow'
    if 'tool.draw-rename' in actions:
        yield 'rename'
    if text.startswith('rename to '):
        yield 'starts with rename to'
    if text.startswith('add two '):
        yield 'starts with add two'
    if text.rstrip(' ?!.')=='who am i':
        yield 'exact who am i ignoring terminal punctuation'
    if 'tool.dialog-reply' in actions and len(actions)>1:
        yield 'catalogue reply plus another call'
    if 'tool.dialog-report' in actions and any(a in ('tool.frame-set','tool.frame-update','tool.dialog-write') for a in actions):
        yield 'write plus report'
    if any(a.startswith('tool.draw-') for a in actions) and any(not a.startswith('tool.draw-') for a in actions):
        yield 'drawing and dialogue in one request'


def training():
    for g in episodes(('train',)):
        if not any(map(reserved,g)):
            for r in g:
                if r['example']!='context':
                    yield r
    for g in supplements(json.loads((DEST/'typed/menu.json').read_text())['stamps'], ('train',)):
        yield from g


def audit():
    texts=set()
    programs=Counter()
    counts=Counter()
    identity=Counter()
    folder=DEST/'typed'
    meta=json.loads((folder/'prepared.json').read_text())
    for name,expected in (('wire.npz',meta['arrays']['wire.npz']),('menu.json',meta['menu'])):
        with (folder/name).open('rb') as f:
            assert file_digest(f,'sha256').hexdigest()==expected
    ops=json.loads((folder/'menu.json').read_text())['catalog']['ops']
    with np.load(folder/'wire.npz',allow_pickle=False) as data:
        idx=np.flatnonzero(~data['dev'])
        gold=data['gold']
        assert meta['dataset']==str(data['digest'])==fingerprint()
    stops=np.flatnonzero(gold[:,2]==0)
    assert np.array_equal(gold[stops,0],np.arange(len(stops)))
    starts=np.r_[0,stops+1]
    for i,r in zip(idx,training(),strict=True):
        line=normalized(r['text'])
        sequence=tuple(ops[k] for k in gold[starts[i]:stops[i],2])
        assert sequence
        programs[sequence]+=1
        texts.add(line)
        counts.update(features(line,sequence))
        if line.rstrip(' ?!.')=='who am i':
            choices=[t for t in r['calls'].split() if t.startswith('choice=')]
            identity[' '.join(choices or sequence)]+=1
    assert sum(programs.values())==871051 and len(programs)==83
    result={'train':dict(total=sum(programs.values()),distinct=len(texts),programs=len(programs),counts=counts,identity=identity)}
    for mode in ('twice-wireVSS','linked-toolVSS'):
        f=ROOT/(mode+'-test.jsonl')
        meta=json.loads(f.with_suffix('.json').read_text())
        with f.open('rb') as raw:
            assert meta['trace']==file_digest(raw,'sha256').hexdigest() and meta['split']=='test'
        groups=defaultdict(Counter)
        sequences=Counter()
        for raw in f.open():
            x=json.loads(raw)
            domain=x['domain']
            if domain not in ('draw','dialog'):
                continue
            text=normalized(x['text'])
            expected=tuple(a['type'] for a in x['gold_calls'])
            actual=tuple(a['type'] for a in x['calls'])
            sequences[expected]+=1
            def count(group):
                groups[group].update(n=1,strict=int(x['ok']),sequence=int(expected==actual))
            count(domain)
            count(domain+(' repeated text' if text in texts else ' new text'))
            count(domain+(' repeated sequence' if expected in programs else ' new sequence'))
            count(domain+(' one call' if len(expected)==1 else ' several calls'))
            for group in features(text,expected):
                count(group)
            for op in set(actual)-set(expected):
                if op in ('tool.draw-reset','tool.draw-clear','tool.draw-remove','tool.draw-delete'):
                    count('extra '+op)
                    if not x['error']:
                        count('committed extra '+op)
        assert sum(sequences.values())==28972
        result[mode]=dict(archive=meta['archive'],trace=meta['trace'],sequences=len(sequences),
                          unseen_sequences=len(set(sequences)-set(programs)),groups=dict(sorted(groups.items())))
    return result


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
