"""Aggregate free conversation by panel, retaining dependence between turns in a session."""
from collections import Counter,defaultdict
import json,sys
import numpy as np
from plausible import read,summarize,inspect,acceptable,root

def grouped(variant):
    counts=Counter()
    by_panel={}
    groups=defaultdict(list)
    for panel in ('short','long','fresh'):
        grades=read(panel)
        path=variant.format(panel)
        row=summarize(panel,[path],grades,False)[path]
        assert not row.get('pending'),path
        for case,_,[(key,t)] in inspect(panel,path):
            groups[panel,case['session']].append(int(bool(t) and grades[key] in acceptable))
        by_panel[panel]=row
        counts.update(row)
    return dict(total=counts,panels=by_panel),groups

def compare(left,right):
    assert left.keys()==right.keys()
    changes=[]
    for k,a in left.items():
        b=right[k]
        assert len(a)==len(b)
        changes.append([sum(b)-sum(a),len(a)])
    delta,totals=np.array(changes).T
    ids=np.random.default_rng(721).integers(len(delta),size=(10000,len(delta)))
    draws=100*delta[ids].sum(1)/totals[ids].sum(1)
    return dict(sessions=len(delta),gain_pp=round(100*delta.sum()/totals.sum(),2),
                paired_bootstrap_95_pp=np.round(np.quantile(draws,[.025,.975]),2).tolist())

def main(waves):
    reference,baseline=grouped('social/{}-greedy')
    report={'social':reference}
    for wave in waves:
        path=f'wave-{wave}/focused/'
        direct,greedy=grouped(path+'{}-greedy')
        direct['vs_social']=compare(baseline,greedy)
        report[path+'greedy']=direct
        for kind in ['rerank','adjacent-145']:
            if not (root/path/('long-'+kind+'.json')).exists():continue
            result,search=grouped(path+'{}-'+kind)
            result['vs_direct']=compare(greedy,search)
            result['vs_social']=compare(baseline,search)
            report[path+kind]=result
    return report

if __name__=='__main__':print(json.dumps(main(sys.argv[1:]),indent=2))
