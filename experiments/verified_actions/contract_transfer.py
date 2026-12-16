"""Same menus and step labels, with or without direct public description matches."""
from collections import Counter
import json
from episodes import HERE
from verify_dialogues import read,counts
from transfer_metrics import contrast,important


def compare(split):
    _,base,noise=read(split)
    _,other,extra=read(split,True)
    assert len(base)==len(other)
    rows=[]
    for (e,m,t),(f,s,r) in zip(base,other,strict=True):
        assert e.uid==f.uid
        rows.append((e,m|s,t|r))
    subsets={'all':rows,'unseen':[r for r in rows if important(r[0])]}
    if split=='test':
        subsets['fresh']=[r for r in rows if r[0].novel and r[0].group=='new']
    arms=('current',.5,*other[0][1])
    result={}
    for name,sub in subsets.items():
        result[name]={str(a):counts(sub,a) for a in arms}
        result[name]['against_base']=contrast(sub,'contracts',.5)
        result[name]['against_permuted']=contrast(sub,'contracts','permuted')
        for a in arms:
            cell=result[name][str(a)]
            print(split,name,a,*[cell[k] for k in ('n','clean','wrong','wrong_shown','repeated','stop')])
    if noise:
        result['social']={str(a):dict(Counter(s[a] for _,s in group))
                          for group in (noise,extra) for a in group[0][1]}
    if split=='dev':
        v=result['unseen']
        result['run_test']=v['contracts']['clean']>max(v['0.5']['clean'],v['permuted']['clean']) and (
            result['all']['contracts']['wrong']<=result['all']['current']['wrong'])
        print('run_test',result['run_test'])
    (HERE/('contracts-'+split+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    from dialogues import evaluate
    evaluate('dev',True)
    if compare('dev')['run_test']:
        evaluate('test',True)
        compare('test')
