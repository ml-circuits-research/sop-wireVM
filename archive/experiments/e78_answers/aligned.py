"""Actual replay where the bot independently chose the same question as the dataset."""
import csv,json,itertools,io
from collections import defaultdict
from collect_answers import BASE,previous,get,panel,multiline,norm,ToolChat,restore,save,corpus
from wirevm.converse import read_turns
from bootstrap import published
from wirevm.textdata import sentences


def aligned():
    chosen={r['uid']:r for r in get('overlap') if int(r['full'])}
    transcripts=defaultdict(dict)
    readings={}
    for r,(u,gs) in zip(panel(),itertools.groupby(previous('readings'),key=lambda a:a['uid']),strict=True):
        assert u==r['uid']
        if u in chosen:
            transcripts[int(r['module'])][u]=int(r['turn'])
            readings[u]=[multiline(z['syntax']) for z in gs]
    for i,index in sorted(transcripts.items()):
        for uid,_,turns in corpus.load(f'scale-soda-{i:04}'):
            if uid not in index:
                continue
            j=index[uid]
            where=turns[j:j+4]
            yield i,uid,j,readings[uid],[t['text'] for t in where]+['']*(4-len(where))


def main():
    bot=ToolChat(io.BytesIO(restore()))
    items=list(aligned())
    texts=[ts[2] for _,_,_,_,ts in items]
    sents=sorted({s for t in texts for s in sentences(t)})
    store=BASE/'aligned-readings.json'
    if store.exists():
        ref=json.loads(store.read_text())
        bot.reader.known.update({r['sentence']:multiline(r['syntax']) if r['syntax'] else None
                                 for r in published(ref['domain'],ref['sha'])})
    graphs=bot.reader.read(sents,jobs=8)
    saved=save('aligned-syntax','sentence syntax',[[t,(g or '').replace('\n',' ')] for t,g in zip(sents,graphs,strict=True)])
    (BASE/'aligned-readings.json').write_text(json.dumps(saved,indent=2)+'\n')
    rows=[]
    for (i,u,j,gs,ts),msg in zip(items,read_turns(texts,reader=bot.reader),strict=True):
        bot.reset()
        question=bot.respond(dict(circuits=gs))['text']
        assert norm(ts[1])==norm(question)
        output=bot.respond(msg)
        rows.append([i,u,j,ts[0],question,ts[2],output['text'],ts[3],bot.explanation.get('act'),
                     ' '.join(bot.evidence or [])])
    assert len(rows)==12
    with (BASE/'aligned.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('module uid turn original bot_question user_continuation bot_reply corpus_continuation act citation'.split())
        w.writerows(rows)


if __name__=='__main__':
    main()
