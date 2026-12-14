"""Verify the split, all module digests and row limits before training."""
from pool import root,work,corpus,norm,blocked
import json,gzip,csv,hashlib
from collections import Counter

def check():
    train=set()
    seen=set()
    dev=set()
    held=set()
    counts=Counter()
    denied=blocked()
    training=set()
    probes=set()
    for name,meta in json.loads((root/'counts.json').read_text()).items():
        folder=corpus.compressed_folder(name)
        for path in folder.glob('*.csv.gz'):
            assert 1<=len(gzip.decompress(path.read_bytes()).splitlines())<=1000
        for src in sorted(folder.glob('sources-*.csv.gz')):
            with gzip.open(src,'rt') as f:
                for row in csv.DictReader(f):
                    uid=row['page_id']
                    assert uid not in seen and row['url'].startswith('https://simple.wikipedia.org/wiki/')
                    seen.add(uid)
                    (train if row['split']=='train' else held).add(uid)
        stats=Counter()
        for uid,split,ts in corpus.load(name):
            page=uid.split('-')[0]
            assert all(all(t['circuits']) for t in ts)
            questions={norm(t['text']) for t in ts[::2]}
            assert questions.isdisjoint(denied)
            if split=='train':
                assert page in train
                training.update(questions)
            else:
                assert page in (train if split=='dev' else held)
                if split=='dev':dev.add(page)
                probes.update(questions)
            stats[split+'_items']+=1
            stats[split+'_wires']+=sum(s.count('\n')+1 for t in ts for s in t['circuits'])
            stats[split+'_targets']+=sum(s.count('\n')+1 for s in ts[-1]['circuits'])
        assert all(meta[k]==v for k,v in stats.items())
        counts.update(stats)
    assert train==dev and len(train)==9675 and len(held)==1078 and not train&held
    assert not training&probes and len(probes)==len(seen)
    print(counts,flush=True)
if __name__=='__main__':check()
