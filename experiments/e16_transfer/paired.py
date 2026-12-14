"""Check same-dialogue score matrices and compare assignments against the matched baseline."""
import csv,json,math
from pathlib import Path
root=Path(__file__).parent

def store(path,rows):
    """Keep one row per dialogue. Verify both assignments use identical prompts and actions."""
    with path.with_suffix('.tmp').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['conversation','prompt_a','reply_a','prompt_b','reply_b','actions_a','actions_b',
                    'nll_aa','nll_ab','nll_ba','nll_bb'])
        for aa,ab,ba,bb in zip(*[iter(rows)]*4,strict=True):
            uid,p,a,_,na=aa
            _,q,b,_,nb=bb
            assert uid==bb[0] and p!=q and a!=b
            assert ab[:3]==[uid,p,b] and ba[:3]==[uid,q,a]
            assert na==ba[4] and nb==ab[4]
            w.writerow([uid,p,a,q,b,na,nb,aa[3],ab[3],ba[3],bb[3]])
    path.with_suffix('.tmp').replace(path)

def scores(tag,expected):
    with (root/tag/'within.csv').open() as f:
        rows=list(csv.reader(f))[1:]
    result={}
    for row in rows:
        aa,ab,ba,bb=map(float,row[7:])
        delta=ab+ba-aa-bb
        assert math.isfinite(delta)
        result[tuple(row[:7])]=(delta>0)-(delta<0)
    assert len(rows)==len(result)==expected['pairs']==len(set(k[0] for k in result))
    assert sum(v==1 for v in result.values())==expected['preferred']
    assert sum(v==0 for v in result.values())==expected['ties']
    return result

def compare(old,new):
    assert old.keys()==new.keys()
    gains=sum(new[k]>old[k] for k in old)
    losses=sum(new[k]<old[k] for k in old)
    n=gains+losses
    p=min(1,2*sum(math.comb(n,i) for i in range(min(gains,losses)+1))/(2**n))
    return dict(gained=gains,lost=losses,unchanged=len(old)-n,sign_test_two_sided=p)

def report():
    curve=json.loads((root/'curve.json').read_text())
    results={tag:scores(tag,row['within']) for tag,row in curve.items()}
    summary={}
    for tag,new in results.items():
        base='wave-10'+tag[7:]
        if tag!=base:
            summary[tag]=dict(baseline=base,**compare(results[base],new))
    return summary

if __name__=='__main__':print(json.dumps(report(),indent=2))
