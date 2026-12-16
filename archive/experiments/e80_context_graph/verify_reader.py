"""Verify offline rVSS fixtures with the current release before running the tests.

A versioned live reading store deliberately ignores unversioned offline files.
Use a fresh WIREVM_CACHE when checking a release from scratch.
"""
import gzip,json
from pathlib import Path
from wirevm.reading import KEPT,Readings


def verify():
    old={}
    for path in sorted(Path(KEPT).glob('*.jsonl.gz')):
        with gzip.open(path,'rt') as src:
            for line in src:
                row=json.loads(line)
                if row['reader']=='rvss':
                    old[row['text']]=row['sop']
    reader=Readings('rvss')
    reader.read(list(old),jobs=4,chunk=260)
    changed=[k for k,v in old.items() if v!=reader.known[k]]
    print(reader.cache_key,len(old),'fixture readings,',len(changed),'changed')
    if changed:
        raise ValueError('rVSS release changed a fixture')


if __name__=='__main__':
    verify()
