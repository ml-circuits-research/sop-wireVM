"""Verify the boundary between scored messages and available result demonstrations."""
import json

from streams import half, read, attributable, key, sha, ROOT
from source import files


def audit(split):
    data, replies, _ = read(split)
    eligible = {key(r) for r in data['rows'] if split=='train' or not half(r)}
    assert set(replies)==eligible
    expected = set()
    for _,name,group in files((split,)):
        if name=='schema.json':
            continue
        for d in group:
            for i,t in enumerate(d['turns']):
                previous = d['dialogue_id'],i-1
                if previous in eligible and any(f.get('service_results') for f in t['frames']):
                    expected.add(previous)
    available,n = attributable(split,replies)
    assert available.keys()==eligible and n==len(expected)
    assert all(v==('' if k in expected else replies[k]) for k,v in available.items())
    return dict(available=len(available),scored_excluded=len(data['rows'])-len(available),
                separate_results=n,excluded_digest=sha(json.dumps(sorted(expected)).encode()))


if __name__=='__main__':
    counts = {s:audit(s) for s in ('train','dev','test')}
    print(counts)
    (ROOT/'origin-check.json').write_text(json.dumps(counts,indent=2)+'\n')
