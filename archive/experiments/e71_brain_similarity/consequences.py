"""E54 frozen table lookup. Only construction heads go into the dense index."""
import json
import sys
from bootstrap import published, DOMAIN
from verify import rows,sides
from wirevm import parse
from wirevm.tools.expectations import indices,literal,project,rank_table
from experiments.e37_planning.export import publish
from paired import ARMS,store,measure
from inputs import ROOT
from stars71 import Bank

E54 = ROOT.parent/'e54_expect'
INDEX = 'toolVSS/brain-event-index-v1'


def index():
    raw = list(sides())
    digest = json.loads((E54/'table.json').read_text())['dataset_manifests']['expectations']
    table = rank_table(published('toolVSS/expect-expectations-v1',digest))
    keys = {}
    for r in rows('construction'):
        if r['usable']=='1':
            text,graph = raw[int(r['head_id'])]
            name = literal(text)
            if name not in keys:
                key = next((k for k in indices(project(parse(graph))[0]) if k in table),None)
                keys[name] = (r['head_id'],key)
    items = []
    for name,(i,key) in sorted(keys.items()):
        if key:
            tails = table[key][1]
            items.append([len(items),i,name,key[0],*tails,*['']*(5-len(tails))])
    assert len(items)==114994 and len(keys)==127736
    sha = publish(INDEX,['index','head_id','text','tier',*(f'tail{i}' for i in range(1,6))],items)
    (ROOT/'index.json').write_text(json.dumps(dict(domain=INDEX,manifest_sha256=sha,heads=len(keys),
                                                rows=len(items),table_sha256=digest),indent=2)+'\n')
    print(len(items),sha)


def read_index():
    spec = json.loads((ROOT/'index.json').read_text())
    index = list(published(INDEX,spec['manifest_sha256']))
    assert all(int(r['index'])==i for i,r in enumerate(index))
    return index


def targets():
    digest = json.loads((E54/'stage3-bootstrap.json').read_text())['manifest_sha256']
    raw = [literal(s) for s,_ in sides()]
    samples = published(DOMAIN,digest)
    for old,new in zip(samples,(r for r in rows('test') if r['usable']=='1'),strict=True):
        assert old['uid']==new['uid'] and old['head_id']==new['head_id']
        target = raw[int(new['tail_id'])]
        yield old['uid'],old['head_id'],old['seen'],raw[int(old['head_id'])],target,int(target in tails(old))


def tails(r):
    return [r['tail'+str(i)] for i in range(1,6) if r['tail'+str(i)]]


def summarize(trace):
    summary = {}
    for group in ('all','seen','unseen'):
        chosen = [r for r in trace if group=='all' or r[2]==group]
        for field,col in [('conversation',0),('head',3)]:
            summary[group+'_'+field] = measure(([r[col],*r[5:10]] for r in chosen),70003)
    return summary


def main():
    from rank import rank
    index = read_index()
    inventory = [r['text'] for r in index]
    samples = list(targets())
    queries = sorted({s[3] for s in samples})
    pos = {t:i for i,t in enumerate(queries)}
    assert len(samples)==193346 and len(queries)==93245
    assert sum(r[5] for r in samples)==20018
    assert sum(r[5] for r in samples if r[2]=='unseen')==173
    bank = Bank('event')
    assert len(bank.ids)==128801
    rankings = {a:rank(bank,a,inventory,queries,1) for a in ARMS[1:]}
    trace = []
    for uid,head,seen,text,target,old in samples:
        hits, choices = [old],[]
        for ids,scores,_ in rankings.values():
            k = pos[text]
            j = int(ids[k,0])
            hits.append(int(j>=0 and target in tails(index[j])))
            choices.extend((j,float(scores[k,0])))
        trace.append([uid,head,seen,text,target,*hits,*choices])
    header = ['uid','head_id','seen','text','target',*ARMS]+[
        f'{a}_{key}' for a in ARMS[1:] for key in ('index','score')]
    store('events',summarize(trace),header,trace,k=1,indices={a:r[2] for a,r in rankings.items()})


if __name__=='__main__':
    if sys.argv[1:]==['index']:
        index()
    else:
        main()
