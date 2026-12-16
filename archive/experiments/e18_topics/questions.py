"""Question frequency and recurrence for the actual practice sources and free dialogue."""
from pathlib import Path
from collections import Counter
import hashlib,json,re,sys
from wirevm import corpus
root=Path(__file__).resolve().parent
prev=root.parent/'e16_transfer'
review=root.parent/'e17_review'
sys.path.insert(0,str(prev))
from mine import base,panels,norm
sys.path.insert(0,str(review))
from panels import inputs
from blind import write
social=['paired-social','paired-recall','paired-polarity','social-practice','practice-values','practice-continuity']
def practice(name):
    blocked=panels()
    rows=iter(corpus.load(name))
    for first in rows:
        block=[first,next(rows)] if name.startswith('paired-') else [first]
        if first[1]!='train':continue
        if any(not all(t['circuits']) or (t['role']=='user' and norm(t['text']) in blocked) for _,_,ts in block for t in ts):continue
        for uid,_,ts in block:yield uid,ts
def questions(t):
    return [norm(s) for s in t['texts'] if '?' in s]
def count(dialogues):
    responses=Counter()
    q=Counter()
    pairs=adjacent=anyq=hassecond=0
    for ts in dialogues:
        previous=None
        for t in ts:
            if t['role']!='assistant':continue
            responses[norm(t['text'])]+=1
            qs=questions(t)
            q.update(qs)
            if previous is not None:
                pairs+=1
                adjacent+=int(bool(previous and qs))
            anyq+=int(bool(qs))
            hassecond+=int(any('?' in s for s in t['texts'][1:]))
            previous=qs
    return dict(turns=responses.total(),distinct=len(responses),with_question=anyq,trailing_question=hassecond,
                questions=q.total(),distinct_questions=len(q),top=q.most_common(10),pairs=pairs,both_questions=adjacent)
def source():
    result={}
    pool=[]
    batch=json.loads((prev/'batches.json').read_text())
    for name in social:
        ts=[ts for uid,ts in practice(name)]
        row=count(ts)
        assert row['turns']==batch['sources'][name]['turn_ends']
        result[name]=row
        pool.extend(ts)
    result['focused']=count(pool)
    result['social_only']=count(ts for name in social if name not in ('paired-recall','practice-values') for uid,ts in practice(name))
    selected=base/'selected.jsonl'
    assert hashlib.sha256(selected.read_bytes()).hexdigest()==json.loads((prev/'selection.json').read_text())['sha256']
    with selected.open() as f:result['soda']=count([json.loads(line)[-1]] for line in f)
    write(root/'training.json',result)
    for k,v in result.items():print(k,v['turns'],v['with_question'],v['trailing_question'],v['top'][:2])
def evaluate(wave):
    result={}
    for k,directory,suffix in [
        ('mixed',prev/f'wave-{wave}/mixed','greedy'),
        ('direct',prev/f'wave-{wave}/focused','greedy'),
        ('selector',review/f'wave-{wave}','selector'),
        ('bpe',review/f'wave-{wave}','bpe'),
        ('brief',root/f'wave-{wave}','brief-greedy'),
        ('brief-search',root/f'wave-{wave}','brief-selector'),
        ('control',root/f'wave-{wave}','control-greedy'),
        ('control-search',root/f'wave-{wave}','control-selector')]:
        if not all((directory/f'{p}-{suffix}.json').exists() for p in ['short','long','fresh']):continue
        groups=[]
        for name in ['short','long','fresh']:
            replies=json.loads((directory/f'{name}-{suffix}.json').read_text())
            for u,r in zip(inputs(name),replies,strict=True):
                if u['turn']=='1' or u['group']!='social':groups.append([])
                if u['group']=='social':groups[-1].append(dict(role='assistant',text=r['text'],texts=r.get('sentences',[])))
        v=result[k]=count(groups)
        assert v['turns']==131
        print(k,v['turns'],v['with_question'],v['trailing_question'],v['pairs'],v['both_questions'],v['top'][:3])
    write(root/f'questions-{wave}.json',result)
if __name__=='__main__':
    if sys.argv[1]=='train':source()
    else:evaluate(int(sys.argv[1]))
