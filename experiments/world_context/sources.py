"""Select from signed recipes by program structure. Never match words in a request."""
import json, gzip, os, hashlib
from pathlib import Path
from collections import Counter
from recipes import episodes, reserved

root = Path(os.environ['WORKDIR'])


def prepare():
    counts = Counter()
    seen = set()
    with (root/'donors.jsonl').open('w') as out, gzip.open(root/'train.jsonl.gz','wt',compresslevel=2) as target:
        for group in episodes(('train',)):
            if any(map(reserved,group)):
                continue
            r = group[0]
            assert r['split']=='train' and int(r['turn'])==0
            target.write(json.dumps(group,separators=(',',':'))+'\n')
            counts['sessions']+=1
            counts['requests']+=sum(x['example']!='context' for x in group)
            if not r['source'].startswith('talk-') or r['example']=='context':
                continue
            calls = r['calls'].split()
            if [x for x in calls if x.startswith('tool.')]!=['tool.dialog-relate','tool.dialog-field','tool.dialog-write']:
                continue
            if r['text'].casefold() in seen:
                continue
            seen.add(r['text'].casefold())
            counts[r['source']]+=1
            out.write(json.dumps({k:r[k] for k in ('source','session','turn','text','syntax','calls','split')})+'\n')
    print(counts,hashlib.sha256((root/'donors.jsonl').read_bytes()).hexdigest())


if __name__ == '__main__':
    prepare()
