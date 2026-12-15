"""Collect adjacent speaker exchanges, preserving dialogue id, order and complete utterances."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import io,json,os,itertools
from bootstrap import published
from experiments.e37_planning.export import publish
from wirevm import corpus
from wirevm.toolvss import ToolChat
from train_ground import restore
from wirevm.corpus import multiline

BASE=Path(__file__).resolve().parent
PREV=BASE.parent/'e75_persona'
STORE=Path(os.environ.get('E78','../external-data/wirevm/e78'))
PROBES=['Yes.', "That's right.", 'No, I changed my mind.', 'Actually, I was wrong.',
        'Yes, I am happy about it.', 'No, it was terrible.', 'I am not sure.',
        'What did I tell you?', 'What did you just ask?', 'It was wonderful.',
        'I meant that I was really tired.']
FOCUS=['Really?', 'What do you mean?']


def norm(text):
    return ' '.join(text.casefold().split())


def previous(name):
    doc=json.loads((PREV/(name+'.json')).read_text())
    yield from published(doc['domain'],doc['sha'])


def get(key):
    doc=json.loads((BASE/'tables.json').read_text())[key]
    yield from published(doc['domain'],doc['sha'])


def panel():
    for row,record in zip(previous('sample'),previous('soda'),strict=True):
        assert row['uid']==record['uid']
        yield {**row,**record}


def save(key,header,rows):
    name='toolVSS/answers-'+key+'-v1'
    return dict(domain=name,n=len(rows),sha=publish(name,header.split(),rows))


def module(args):
    i,bank,ref=args
    records=[]
    matched=[]
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        if uid in ref:
            r=ref[uid]
            j=int(r['turn'])
            assert ts[j]['text']==r['text']
            after=ts[j+1:j+3]
            eligible=len(after)==2 and after[0]['role']!=ts[j]['role']==after[1]['role']
            actual=norm(r['original_reply'])
            full=bool(eligible and actual==norm(after[0]['text']))
            tail=bool(eligible and actual==norm(after[0]['texts'][-1]))
            matched.append([uid,j,r['original_act'],r['original_reply'],int(eligible),int(full),int(tail)])
        for j in range(1,len(ts)-2):
            question=ts[j]
            label=bank.get(norm(question['texts'][-1]))
            if not label or any(ts[a]['role']==ts[a+1]['role'] for a in range(j-1,j+2)):
                continue
            if any(not t['text'] or '\n' in t['text'] or '\r' in t['text'] for t in ts[j-1:j+3]):
                continue
            records.append([i,uid,j,label,int(norm(question['text']) in bank),
                            *[t['text'] for t in ts[j-1:j+3]]])
    return records,matched


def main():
    bot=ToolChat(io.BytesIO(restore()))
    bank={norm(t):k for k,ts in bot.kb['bank'].items() for t in ts if t.endswith('?')}
    refs=defaultdict(dict)
    for row in panel():
        if '?' in row['original_reply']:
            refs[int(row['module'])][row['uid']]=row
    groups=dict(train=[],dev=[],test=[])
    matched=[]
    with ProcessPoolExecutor(12) as pool:
        jobs=[(i,bank,refs[i]) for i in range(145)]
        for i,(rs,ms) in enumerate(pool.map(module,jobs)):
            groups['train' if i<100 else 'dev' if i<120 else 'test'].extend(rs)
            matched.extend(ms)
            if i in (24,49,74,99,119,144):
                print('through',i,{k:len(v) for k,v in groups.items()},flush=True)
    assert len(matched)==sum(len(x) for x in refs.values())
    tables={}
    for group,rs in groups.items():
        tables[group]=save(group,'module uid question_index family standalone prior question answer reaction',rs)
    tables['overlap']=save('overlap','uid turn act reply eligible full last',matched)
    (BASE/'tables.json').write_text(json.dumps(tables,indent=2)+'\n')
    print(Counter((r[-3],r[-2],r[-1]) for r in matched),flush=True)


if __name__=='__main__':
    main()
