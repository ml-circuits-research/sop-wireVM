"""Freeze longer speaker replays independently of all model scores."""
import csv,hashlib,json,random,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import Counter
import io
from wirevm import corpus
from wirevm.converse import open_chat
from experiments.e63_support.assemble import build

ROOT=Path(__file__).parent
FROZEN=ROOT/'long-sources.csv'


def source(i):
    with (ROOT.parent/'e58_replies/panel.csv').open() as f:
        old={r['uid'] for r in csv.DictReader(f)}
    part=[]
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        if uid in old:
            continue
        turns=[t for t in ts if t['role']==ts[0]['role']]
        if len(turns)<10:
            continue
        rank=hashlib.sha256(f'e63-long/{i}/{uid}'.encode()).hexdigest()
        digest=hashlib.sha256(json.dumps(turns[:10],sort_keys=True).encode()).hexdigest()
        part.append((rank,i,uid,digest,turns[:10]))
    return part


def select():
    with ProcessPoolExecutor(9) as p:
        rows=sorted(row for batch in p.map(source,range(120,145)) for row in batch)
    if len(rows)<20:
        raise ValueError(f'Only {len(rows)} qualifying conversations')
    print('eligible',len(rows),flush=True)
    return rows[:20]


def escape(t):
    return t.replace('|','&#124;').replace('\n',' ').replace('\r',' ')


def main():
    rows=select()
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['order_hash','module','uid','sha256_first_ten'])
    for r in rows:
        w.writerow(r[:4])
    if '--freeze' in sys.argv:
        if FROZEN.exists() and FROZEN.read_text()!=buf.getvalue():
            raise ValueError('Changed selection')
        FROZEN.write_text(buf.getvalue())
        return
    assert FROZEN.read_text()==buf.getvalue()
    models=[open_chat(path,strategy='toolVSS') for path in ['models/toolVSS-e60.zip',io.BytesIO(build())]]
    counts=[Counter(),Counter()]
    all_texts=[set(),set()]
    lines=['# 20 longer conversations · blind review','',
           'Choose a column or a tie and mark the first reply that feels misplaced. The user messages come from one speaker in an existing SODA conversation. Later messages originally followed different replies, so focus on how each assistant reacts to what it actually received.','']
    keys=['A']*10+['B']*10
    random.Random(637001).shuffle(keys)
    changed=0
    for n,(_,i,uid,_,ts) in enumerate(rows):
        lines.extend([f'## {n+1:02}','','| Turn | User | A | B |','|---:|---|---|---|'])
        previous=[set(),set()]
        for bot in models:
            bot.reset()
        for j,t in enumerate(ts,1):
            pair=[]
            for k,bot in enumerate(models):
                text=bot.respond(dict(circuits=t['circuits']))['text']
                counts[k]['turns']+=1
                counts[k]['empty']+=not text
                counts[k]['repeat']+=text in previous[k]
                counts[k]['questions']+='?' in text
                previous[k].add(text)
                all_texts[k].add(text)
                pair.append(escape(text) or '∅')
            changed+=pair[0]!=pair[1]
            if keys[n]=='B':
                pair.reverse()
            lines.append(f"| {j} | {escape(t['text'])} | {pair[0]} | {pair[1]} |")
        lines.extend(['','Preference ____   First awkward turn ____   Reason ____',''])
    result={'changed':changed}
    for k,tag in enumerate(['e60','e63']):
        result[tag]=dict(counts[k],distinct=len(all_texts[k]))
    (ROOT/'long-results.json').write_text(json.dumps(result,indent=2)+'\n')
    (ROOT/'review-20.md').write_text('\n'.join(lines).rstrip()+'\n')
    with (ROOT/'review-key.csv').open('w') as f:
        csv.writer(f,lineterminator='\n').writerows([['session','e60_column'],*enumerate(keys,1)])
    print(result)


if __name__=='__main__':
    main()
