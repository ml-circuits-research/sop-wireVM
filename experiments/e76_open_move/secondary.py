"""Exploratory controls. No selection among models or changes to the primary result."""
from collections import Counter,defaultdict
import csv,json,sys,io,tarfile
import numpy as np
from score_moves import norm,compare,networks
from learn_moves import open_move,query,fit,SEED
from move_data import P,get,source,publish,published,digest


def main():
    train = list(get('train'))
    by_pair,by_text,by_state = (defaultdict(Counter) for _ in range(3))
    counts = Counter()
    for r in train:
        txt,prev,target = norm(r),r['previous'],r['target']
        by_pair[txt,prev][target]+=1
        by_text[txt][target]+=1
        by_state[prev][target]+=1
        counts[target]+=1
    if '--fit' in sys.argv:
        report = fit(train,sorted(counts),'words')
        assert report['orders']==json.loads((P/'training.json').read_text())['state']['orders']
        (P/'word-fit.json').write_text(json.dumps(report,indent=2)+'\n')
    assert digest((P/'words.npz').read_bytes())==json.loads((P/'word-fit.json').read_text())['sha']
    with np.load(P/'words.npz') as z:
        model = dict(z)
    current,state = networks()
    spec = json.loads((P/'test-predictions.json').read_text())
    pred = published(spec['domain'],spec['sha'])
    comparisons = defaultdict(list)
    valid = defaultdict(Counter)
    trace = []
    for r,out in zip(get('test'),pred,strict=True):
        txt,prev,target = norm(r),r['previous'],r['target']
        valid[txt,prev][target]+=1
        pred_counts = (by_pair.get((txt,prev)) or by_text.get(txt) or by_state.get(prev) or counts).most_common(1)[0][0]
        g = query(r['utterance'])
        context = prev.split('+')
        pred_words = open_move.predict(model,g,context)
        assert out['current']==open_move.predict(current,g)
        assert out['state']==open_move.predict(state,g,context)
        trace.append([r['dialogue'],r['turn'],pred_counts,pred_words])
        for name,guess in [('counts',pred_counts),('words',pred_words)]:
            case = (r['dialogue'],target==guess,target==out['state'])
            comparisons[name].append(case)
            if txt not in by_text:
                comparisons[name+'_unseen'].append(case)
    domain = 'toolVSS/short-moves-controls-v1'
    summary = dict(domain=domain,sha=publish(domain,['dialogue','turn','counts','words'],trace),
        conflicts=sum(len(c)>1 for c in valid.values()),keys=len(valid),
        rows_with_conflicts=sum(sum(c.values()) for c in valid.values() if len(c)>1),
        paired={k:compare(v,SEED) for k,v in comparisons.items()})
    (P/'secondary.json').write_text(json.dumps(summary,indent=2)+'\n')
    for k,r in summary['paired'].items():
        print(k,r['original']['count'],r['vector']['count'],r['delta'])


if __name__=='__main__':
    main()
