"""An additional blind ten-turn replay, using rVSS for every input."""
import csv,hashlib,io,json,sys,random
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from experiments.e63_support.long_review import source,escape,FROZEN
from experiments.e63_support.assemble import build as baseline
from assemble_reactions import ROOT,build
from wirevm.toolvss import ToolChat
from wirevm.converse import read_turns
from wirevm import textdata

MANIFEST=ROOT/'long-sources.csv'


def pick():
    excluded=set()
    for name in [FROZEN,*sorted((ROOT.parent/'e65_choice').glob('decisions-*.csv'))]:
        with name.open() as f:
            excluded.update(r['uid'] for r in csv.DictReader(f))
    assert len(excluded)>5000
    with ProcessPoolExecutor(8) as pool:
        rows=sorted((hashlib.sha256(f'e66/{i}/{uid}'.encode()).hexdigest(),i,uid,digest,turns)
                    for group in pool.map(source,range(120,145))
                    for _,i,uid,digest,turns in group if uid not in excluded)
    print('eligible',len(rows),flush=True)
    assert len(rows)>=20
    return rows[:20]


def main():
    rows=pick()
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['order_hash','module','uid','sha256_first_ten'])
    w.writerows([r[:4] for r in rows])
    if '--freeze' in sys.argv and not MANIFEST.exists():
        MANIFEST.write_text(buf.getvalue())
        return
    if MANIFEST.read_text()!=buf.getvalue():
        raise ValueError('unexpected panel')
    if '--freeze' in sys.argv:
        return
    order=['A']*10+['B']*10
    random.Random(660013).shuffle(order)
    models=[ToolChat(io.BytesIO(archive)) for archive in (baseline(),build('e63'))]
    reader=models[0].reader
    reader.read([s for *_,turns in rows for t in turns for s in textdata.sentences(t['text'])],jobs=8)
    lines=['# 20 conversations · blind rVSS replay','',
           'Pick A, B or a tie per conversation. Mark the first awkward turn and give a short reason. A repeated message can be a problem even when the wording changes. Each user follows an archived conversation and may refer to an answer that neither assistant gave.','']
    counts=[Counter(),Counter()]
    texts=[set(),set()]
    changed=unread=0
    trace=hashlib.sha256()
    for n,(*_,turns) in enumerate(rows):
        lines.extend([f'## {n+1:02}','','| Turn | User | A | B |','|---:|---|---|---|'])
        for bot in models:
            bot.reset()
        past=[set(),set()]
        for j,t in enumerate(turns,1):
            user=read_turns([t['text']],reader=reader)[0]
            unread+=int(not user['circuits'] or not all(user['circuits']))
            trace.update(json.dumps(user['circuits'],separators=(',',':')).encode()+b'\n')
            pair=[]
            for k,bot in enumerate(models):
                answer=bot.respond(user)['text']
                counts[k]['turns']+=1
                counts[k]['empty']+=not answer
                counts[k]['repeat']+=answer in past[k]
                counts[k]['question']+='?' in answer
                counts[k]['tone']+=bool(bot.explanation.get('appraisal'))
                past[k].add(answer)
                texts[k].add(answer)
                pair.append(escape(answer) or '∅')
            changed+=pair[0]!=pair[1]
            if order[n]=='B':
                pair.reverse()
            lines.append(f"| {j} | {escape(t['text'])} | {pair[0]} | {pair[1]} |")
        lines.extend(['','Preference ____   First awkward turn ____   Reason ____',''])
    result=dict(reader=reader.cache_key,input_sha256=trace.hexdigest(),unread=unread,changed=changed,
                e63=dict(counts[0],distinct=len(texts[0])),e66=dict(counts[1],distinct=len(texts[1])))
    (ROOT/'long-results.json').write_text(json.dumps(result,indent=2)+'\n')
    (ROOT/'review-20.md').write_text('\n'.join(lines).rstrip()+'\n')
    with (ROOT/'review-key.csv').open('w') as f:
        csv.writer(f,lineterminator='\n').writerows([['session','e63_column'],*enumerate(order,1)])
    print(result,flush=True)


if __name__=='__main__':
    main()
