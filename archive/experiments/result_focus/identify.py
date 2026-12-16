"""Estimate retrospective link identification separately from the choice of operations."""
import argparse
import json
from collections import Counter
import torch
from learn import HERE,STORE,PLAN,q,load,trained,link,WEIGHTS
from hidden import rows_from,publish
from wirevm.tools.result_focus import frame_features

STAGES=('prior','user','system')
COLUMNS=('dialogue','result_turn','next_turn','count','target','user_literal','system_literal')
TEST_FIELDS=COLUMNS+tuple(k+'_'+m for k in STAGES for m in WEIGHTS)+('semantic_reverse','ordered_reverse')


def records(split):
    models=list(trained())
    for uid,i,j,y,views in load(split):
        n=len(views[0][0])
        basic=(uid,i,j,n,y,views[1][1],views[2][1])
        if split=='train':
            yield basic
            continue
        outputs=[model.pick(x) for x,_ in views for model in models]
        # Reverse rows, then recreate the same public index properties at the new ranks.
        x=views[1][0]
        reverse=x[::-1].copy()
        reverse[:,-3:]=x[:,-3:]
        selected=[m.pick(reverse) for m in models]
        restored=[n-1-k if k>=0 else -1 for k in selected]
        assert restored[0]==outputs[2]
        yield (*basic,*outputs,*restored)


def summarize(rows,split):
    assert all(0<=r['target']<r['count'] and r['result_turn']%2==r['next_turn']%2==1
               and r['result_turn']<r['next_turn'] for r in rows)
    def summary(group):
        result=dict(n=len(group),first=sum(r['target']==0 for r in group),
                    random=sum(1/r['count'] for r in group))
        if split!='train':
            for key in TEST_FIELDS[len(COLUMNS):]:
                result[key]=sum(r[key]==r['target'] for r in group)
            for name in WEIGHTS:
                k='user_'+name
                result[k+'_ties']=sum(r[k]<0 for r in group)
                result[k+'_reversal_changes']=sum(r[k]!=r[name+'_reverse'] for r in group)
                result[k+'_changes_after_user']=sum(r[k]!=r['prior_'+name] for r in group)
        return result
    report=dict(all=summary(rows),no_literal=summary([r for r in rows if not r['user_literal']]),
                with_literal=summary([r for r in rows if r['user_literal']]))
    if split=='train':
        assert report['all']['n']==8138 and report['all']['first']==4772
    return report


if __name__=='__main__':
    torch.set_num_threads(1)
    parser=argparse.ArgumentParser()
    parser.add_argument('split',choices=('train','dev','test'))
    parser.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    split=args.split
    path=HERE/(split+'-links.json')
    tag='result-links-'+split
    fields=COLUMNS if split=='train' else TEST_FIELDS
    if args.verify:
        digest=q.load(path)['manifest']
    else:
        raw=list(records(split))
        digest=publish('toolVSS/'+tag+'-v1',fields,raw)
    rows=rows_from(tag,digest,fields)
    if not args.verify:
        assert raw==[tuple(r[k] for k in fields) for r in rows]
    result=dict(protocol=PLAN,manifest=digest,**summarize(rows,split))
    print(split,result['all'],flush=True)
    if args.verify:
        assert result==q.load(path)
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
