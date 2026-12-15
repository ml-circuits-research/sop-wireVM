"""Run both turns through the same packaged model. Vary the first user message within question."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv,itertools,json,io,sys
from collect_answers import BASE,PREV,PROBES,FOCUS,panel,previous,save,get,multiline,restore,ToolChat
from wirevm.reading import Readings


def sessions():
    readings=itertools.groupby(previous('readings'),key=lambda r:r['uid'])
    for parent,(uid,rs) in zip(panel(),readings,strict=True):
        assert uid==parent['uid']
        if parent['original_reply'] in FOCUS:
            yield uid,parent['original_reply'],[multiline(r['syntax']) if r['syntax'] else None for r in rs]


def process(args):
    bot=ToolChat(io.BytesIO(restore()))
    query,groups=args
    q=dict(circuits=[bot.reader.read([query])[0]])
    rows=[]
    for uid,previous_reply,gs in groups:
        bot.reset()
        opening=bot.respond(dict(circuits=gs))
        actual=opening['text']
        out=bot.respond(q)
        source=bot.evidence
        citation=bool(source and isinstance(source,(list,tuple)) and any(str(x).split('.')[0]=='u0' for x in source))
        calls=' '.join(c.type for c in bot.calls)
        rows.append([uid,previous_reply,actual,int(bool(gs) and all(gs)),query,bot.explanation.get('act'),
                     out['text'],int(citation),calls])
    return rows


def measure():
    bot=ToolChat(io.BytesIO(restore()))
    graphs=bot.reader.read(PROBES)
    assert all(graphs)
    if not (BASE.parent.parent/'readings/e78-probes-rvss.jsonl.gz').exists():
        bot.reader.keep(PROBES,'e78-probes-rvss')
    groups=list(sessions())
    with ProcessPoolExecutor(6) as pool:
        runs=list(pool.map(process,[(t,groups) for t in PROBES]))
    rows=[r for block in runs for r in block]
    results=save('probes','uid expected_question actual_question readable probe action reply cited calls',rows)
    results.update(first_changed=sum(r[1]!=r[2] for r in rows),cited=sum(r[7] for r in rows),
                   empty=sum(not r[6] for r in rows),unread=sum(not r[3] for r in runs[0]),bases=len(groups))
    with (BASE/'probes.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['question','probe','count','distinct_outputs','most_common','frequency','distinct_on_readable'])
        for question in FOCUS:
            for block in runs:
                matched=[r for r in block if r[1]==question]
                c=Counter(r[6] for r in matched)
                w.writerow([question,block[0][4],len(matched),len(c),*c.most_common(1)[0],
                            len(set(r[6] for r in matched if r[3]))])
    (BASE/'probes.json').write_text(json.dumps(results,indent=2)+'\n')
    print(results)


def summary():
    joined=list(panel())
    overlap=list(get('overlap'))
    counts=Counter(r['original_reply'] for r in joined)
    report=dict(total=len(joined),distinct=len(counts),common=counts.most_common(8),questions=len(overlap),
                eligible=sum(int(r['eligible']) for r in overlap),full=sum(int(r['full']) for r in overlap),
                last=sum(int(r['last']) for r in overlap),types=Counter(r['act'] for r in overlap))
    for s in ['train','dev','test']:
        rows=list(get(s))
        report[s]=dict(n=len(rows),unique=len(set(r['uid'] for r in rows)),
                       standalone=sum(int(r['standalone']) for r in rows),by_family=Counter(r['family'] for r in rows),
                       focus=Counter(r['question'] for r in rows if r['question'] in FOCUS))
    (BASE/'coverage.json').write_text(json.dumps(report,indent=2)+'\n')
    print('eligible, matches, last',report['eligible'],report['full'],report['last'])


if __name__=='__main__':
    summary()
    measure()
