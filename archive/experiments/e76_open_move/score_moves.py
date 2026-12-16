"""Use the stored float16 networks and cluster paired outcomes by complete dialogue."""
import csv,itertools,json
from collections import Counter,defaultdict
import numpy as np
from move_data import P,get,digest,publish,published
from learn_moves import SEED,ARMS,query,open_move
from intervals import compare

METHODS = ['current','state','permuted','majority']
HEADER = ['dialogue','turn','readable',*METHODS]


def networks():
    stats = json.loads((P/'training.json').read_text())
    found = []
    for arm in ARMS:
        path = P/(arm+'.npz')
        assert digest(path.read_bytes())==stats[arm]['sha']
        with np.load(path,allow_pickle=False) as weights:
            found.append(dict(weights))
    return found


def norm(r):
    return r['utterance'].casefold()


def infer(split,train,rows):
    current,state = networks()
    votes = defaultdict(Counter)
    global_counts = Counter()
    for r in train:
        votes[r['previous']][r['target']]+=1
        global_counts[r['target']]+=1
    perm = np.random.default_rng(SEED).permutation([r['previous'] for r in rows])
    traces = []
    for r,fake in zip(rows,perm,strict=True):
        g = query(r['utterance'])
        prev = r['previous']
        majority = (votes[prev] or global_counts).most_common(1)[0][0]
        out = [open_move.predict(current,g),open_move.predict(state,g,prev.split('+')),
               open_move.predict(state,g,str(fake).split('+')),majority]
        ok = bool(g and all(g))
        traces.append([r['dialogue'],r['turn'],int(ok),*out])
    domain = 'toolVSS/short-moves-'+split+'-predictions-v1'
    receipt = dict(domain=domain,sha=publish(domain,HEADER,traces))
    (P/(split+'-predictions.json')).write_text(json.dumps(receipt,indent=2)+'\n')


def summarize(split,train,rows):
    spec = json.loads((P/(split+'-predictions.json')).read_text())
    traces = list(published(spec['domain'],spec['sha']))
    known = {r['target'] for r in train}
    previous = {r['previous'] for r in train}
    seen = {norm(r) for r in train}
    labels = defaultdict(Counter)
    for r in rows:
        labels[norm(r)][r['target']]+=1
    totals = defaultdict(Counter)
    tests = defaultdict(list)
    examples = defaultdict(list)
    for r,t in zip(rows,traces,strict=True):
        assert (r['dialogue'],r['turn'])==(t['dialogue'],t['turn'])
        true = r['target']
        answer = [true==t[m] for m in METHODS]
        subsets = ['all','seen' if norm(r) in seen else 'new_text']
        if true not in known:
            subsets.append('unseen_combination')
        if r['previous'] not in previous:
            subsets.append('unseen_state')
        if len(labels[norm(r)])>1:
            subsets.append('ambiguous')
            examples[norm(r)].append([r['utterance'],r['dialogue'],r['turn'],r['previous'],true,t['current'],t['state']])
        for k in subsets:
            totals[k].update(n=1,unread=int(t['readable']=='0'),**dict(zip(METHODS,map(int,answer))))
            if k in ('all','ambiguous','new_text'):
                tests[k].append([r['dialogue'],*answer[:2]])
    out = dict(counts=totals,paired={k:compare(v,SEED) for k,v in tests.items()},
               distinct_text=len(labels),ambiguous_text=len(examples),dialogs=len({r['dialogue'] for r in rows}))
    (P/(split+'.json')).write_text(json.dumps(out,indent=2)+'\n')
    print(split,dict(totals),out['paired']['all']['delta'])
    if split=='test':
        count = 0
        with (P/'examples.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('text dialogue turn previous gold current state'.split())
            # Pick by frequency and source order, never by prediction.
            for text,group in sorted(examples.items(),key=lambda item:(-len(item[1]),item[0])):
                pair = next(((a,b) for a,b in itertools.combinations(group,2)
                             if a[0]==b[0] and a[3]!=b[3] and a[4]!=b[4]),None)
                if pair:
                    w.writerows(pair)
                    count+=1
                if count==20:
                    break


if __name__=='__main__':
    import sys
    train = list(get('train'))
    for split in ['dev','test']:
        rows = list(get(split))
        if '--run' in sys.argv:
            infer(split,train,rows)
        summarize(split,train,rows)
