"""Use exact diagram utterances with a single supported action as potential history."""
import json,gzip
from metrics import ROOT

dest=ROOT/'boards-v1'
if __name__=='__main__':
    dest.mkdir(exist_ok=False)
    distinct=set()
    with gzip.open(ROOT/'train.jsonl.gz') as src, (dest/'edits.jsonl').open('xb') as out, (dest/'requests.jsonl').open('xb') as requests:
        for line in src:
            if not any(k in line for k in (b'tool.draw-node ',b'tool.draw-arrow ',b'tool.draw-set ',
                                            b'talk-reference-object',b'talk-reference-person')):
                continue
            group=json.loads(line)
            r=group[0]
            assert r['split']=='train' and r['turn']=='0'
            if r['source'] in ('talk-reference-object','talk-reference-person'):
                key=r['source'],r['session']
                if key in distinct:continue
                if any('tool.draw-' in x['calls'] for x in group):continue
                requests.write(line)
                distinct.add(key)
            elif r['example']!='context' and r['calls'].count('tool.')==1 and r['calls'].split()[1] in (
                    'tool.draw-node','tool.draw-arrow','tool.draw-set'):
                out.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
    print('Distinct train episodes',len(distinct))
