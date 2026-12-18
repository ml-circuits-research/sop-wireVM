"""Publish exact snapshot hashes without repeating the same SOP strings at every decision."""
import json
from pathlib import Path
import shutil
import sys
import gzip
from itertools import zip_longest

from archive import table
from curate import Edition, digest, require, read_csv
from snapshots import signed, FORMAT


def compact(source, out):
    base=Edition(source)
    require('checkpoint' in base.info and 'snapshots' not in base.info, 'Expect a raw continuation')
    manifest=list(read_csv((source/'manifest.csv').read_bytes()))
    out.mkdir()
    for part in manifest:
        name=part['part']
        dest=out/name
        dest.parent.mkdir(exist_ok=True)
        if not name.startswith('contexts/'):
            shutil.copyfile(source/name,dest)
            continue
        raw=gzip.decompress((source/name).read_bytes())
        require(digest(raw)==part['sha256'],'Input changed')
        from archive import original
        records=[signed({k:original(v) for k,v in r.items()}) for r in read_csv(raw)]
        small=table(records)
        dest.write_bytes(gzip.compress(small,mtime=0))
        part['sha256']=digest(small)
        del records,raw
    (out/'manifest.csv').write_bytes(table(manifest))
    info=dict(base.info,snapshots=FORMAT,original_manifest=base.stamp['manifest'])
    (out/'edition.json').write_text(json.dumps(info,sort_keys=True,indent=2)+'\n')
    (out/'README.md').write_text((source/'README.md').read_text()+'''
## Interrupted run and reconstruction

Only previously committed training conversations supply context. The saved continuation includes diagnostic failures. End of credit is a collection boundary, never an assistant action or a training target. See edition.json for the attempted, stopped and unstarted sessions.

The contexts table stores four SHA-256 digests per decision. The complete SOP snapshots are reconstructed by sop-wireVM experiments/simulated_conversation/curate.py Edition.rows("contexts"). Start with the public_context of the turn. After each accepted action append the action and result, each separated by one newline. A rejection appends nothing. The saved world stays equal to before until commit, when it becomes after. The decoder checks all four digests on each step. All other tables retain the original bytes.
''')
    restored=Edition(out)
    n=0
    for a,b in zip_longest(base.rows('contexts'),restored.rows('contexts')):
        require(a==b,'Different reconstructed context')
        n+=1
    require(n==base.info['retained']['decisions'],'Different decision count')
    print(out.name,n,'decisions checked')


if __name__=='__main__':compact(*map(Path,sys.argv[1:]))
