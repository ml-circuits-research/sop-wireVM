"""Read only development traces. Changed world state can never earn a semantic pass."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import csv,gzip,io,json,sys

DATA=Path('../sop-llm-dataset/dataset/assistant/editor-adjudication-v1')
OUT=Path(__file__).parent/'results'
BOOK=Path('worlds/editor/replies.sop')

def digest(b):
    return sha256(b).hexdigest()

def key(r):
    return r['source'],r['session'],str(r['turn'])

def annotate(original,votes,left,right):
    """Never turn uncertainty, silence or absence from a shortlist into a negative."""
    left,right=set(left),set(right)
    direct={k for k,x in votes.items() if x=='PP'}
    negative={k for k,x in votes.items() if x=='II'}
    # A new label proposed in open choice must be selected independently by
    # both providers and must not contradict an explicit direct judgement.
    fresh=(left&right)-set(votes)
    allowed=direct|fresh
    status=votes[original]
    if status=='II':
        # Replacing the only target requires support from the full catalogue.
        allowed=allowed&(left|right)
        action='replace' if allowed else 'reject'
    elif status=='PP':
        action='expand' if len(allowed)>1 else 'keep'
    else:
        action='partial' if allowed else 'review'
    return action,sorted(allowed),sorted(negative)

def load(directory=DATA):
    spec=json.loads((directory/'manifest.json').read_text())
    assert spec['split']=='dev' and spec['book']==digest(BOOK.read_bytes())
    result={}
    for entry in spec['shards']:
        raw=gzip.decompress((directory/entry['path']).read_bytes())
        assert digest(raw)==entry['sha256'] and raw.count(b'\n')==entry['rows']+1<=1000
        for row in csv.DictReader(io.StringIO(raw.decode())):
            assert key(row) not in result and row['turn']=='0'
            votes=dict(x.split('=') for x in row['group_votes'].split())
            action,accept,deny=annotate(row['original'],votes,row['sonnet_choices'].split(),row['luna_choices'].split())
            assert (action,accept,deny)==(row['status'],row['accepted_groups'].split(),row['rejected_groups'].split())
            assert votes[row['original']]==row['reference_votes']
            result[key(row)]=row
    assert len(result)==spec['rows']==2100
    assert Counter(r['status'] for r in result.values())==spec['actions']
    return result

def assess(r,annotation,phrases):
    assert key(r)==key(annotation) and digest(r['text'].encode())==annotation['sha256']
    group=annotation['original']
    assert r['gold_response']==phrases[group] and r['gold_calls']==[
        dict(type='tool.dialog-reply',args=dict(source='user',choice='speech.'+group))]
    if r['error'] or not r['stateEqual'] or r['altered'] or not r['response'].strip():
        return 'invalid'
    if len(r['calls'])!=1 or r['calls'][0]['type']!='tool.dialog-reply':return 'outside'
    args=r['calls'][0]['args']
    chosen=args['choice'].removeprefix('speech.')
    if args.get('source')!='user' or r['response']!=phrases[chosen]:return 'outside'
    if chosen in annotation['accepted_groups'].split():return 'accepted'
    if chosen in annotation['rejected_groups'].split():return 'rejected'
    return 'unknown'

def measure(rows,index,phrases):
    seen=set()
    stats=Counter()
    by_source=defaultdict(Counter)
    for r in rows:
        if len(r.get('gold_calls',[]))!=1 or r['gold_calls'][0]['type']!='tool.dialog-reply':continue
        k=key(r)
        assert k not in seen
        seen.add(k)
        verdict=assess(r,index[k],phrases)
        for s in (stats,by_source[r['source']]):
            s['total']+=1
            s['strict']+=int(r['ok'])
            s[verdict]+=1
            s['accepted_alternative']+=int(not r['ok'] and verdict=='accepted')
            s['rejected_copy']+=int(r['ok'] and verdict=='rejected')
            s['unresolved_copy']+=int(r['ok'] and verdict=='unknown')
    assert seen==set(index)
    return dict(counts=stats,by_source=by_source)

if __name__=='__main__':
    import os
    from panel import replies
    idx=load()
    report={}
    for mode in ('toolVSS','wireVSS'):
        path=Path(os.environ['R'])/(mode+'-own.jsonl')
        with path.open() as f:out=measure(map(json.loads,f),idx,replies())
        report[mode]=dict(**out,trace=digest(path.read_bytes()))
        print(mode,out['counts'])
    (OUT/'semantic.json').write_text(json.dumps(report,indent=2)+'\n')
