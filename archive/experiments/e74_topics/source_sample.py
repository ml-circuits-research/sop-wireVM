"""Take a deterministic sample from every held-out module before running either model."""
import csv,json
from concurrent.futures import ProcessPoolExecutor
from event_data import HERE,STORE,corpus,key
from wirevm.converse import read_turns
from wirevm.reading import Readings
from experiments.e37_planning.export import publish


def sample(i):
    with (HERE/'panel.csv').open() as f:
        chosen = {r['uid']:r['sha256_first_ten'] for r in csv.DictReader(f)}
    proposals,dialogs = [],{}
    for uid,_,turns in corpus.load(f'scale-soda-{i:04}'):
        users = [t for t in turns if t['role']==turns[0]['role']]
        if uid in chosen:
            assert key(json.dumps(users[:10],sort_keys=True))==chosen[uid]
            dialogs[uid] = [t['text'] for t in users[:10]]
        else:
            for j,t in enumerate(users):
                proposals.append((key(f'E74-S|{uid}|{j}'),uid,j,t['text']))
    return i,sorted(proposals)[:80],dialogs


def main():
    isolated,dialog = [],{}
    with ProcessPoolExecutor(12) as pool:
        for i,rows,dialogs in pool.map(sample,range(120,145)):
            isolated.extend([i,uid,j,t] for _,uid,j,t in rows)
            dialog.update(dialogs)
    assert len(isolated)==2000 and len(dialog)==20
    with (HERE/'panel.csv').open() as f:
        series = [(r['uid'],dialog[r['uid']]) for r in csv.DictReader(f)]
    texts = [t for _,_,_,t in isolated]+[t for _,ts in series for t in ts]
    reader = Readings('rvss')
    from wirevm import textdata
    reader.read([s for t in texts for s in textdata.sentences(t)],jobs=12,chunk=80)
    graphs = read_turns(texts,reader=reader)
    print('rows',len(graphs),'unread',sum(not g['circuits'] or not all(g['circuits']) for g in graphs),flush=True)
    records = []
    for i,(t,g) in enumerate(zip(texts,graphs,strict=True)):
        for j,s in enumerate(g['circuits'] or ['']):
            records.append([i,j,t,(s or '').replace('\n',' ')])
    data = dict(isolated=[r[:3] for r in isolated],panel=[uid for uid,ts in series])
    domain = 'toolVSS/reaction-inputs-v1'
    digest = publish(domain,'id sentence text syntax'.split(),records)
    out = dict(domain=domain,sha=digest,reader=reader.cache_key,turns=len(texts),rows=len(records))
    index = 'toolVSS/reaction-sample-v1'
    out.update(index=index,index_sha=publish(index,['module','uid','turn'],data['isolated']))
    (HERE/'read.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out)


if __name__=='__main__':
    main()
