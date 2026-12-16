"""Audit complete predictions, after generation. No frame or label is visible to the model."""
from novel import features,root,work,cases,Counter,keys
from domain import data,follow
import phrasing as transfer
import pickle,sys,json,csv,re

def norm(s):return ' '.join(re.findall(r'\w+',s.casefold()))
def direction(d,val,text):
    matches=set()
    for i,(intent,_) in enumerate(follow[d]):
        for pattern in data[d][1][intent][1].split('|'):
            if norm(pattern.replace('#',val))==norm(text):
                matches.add('positive' if (i==0)==(d=='belongings') else 'negative')
    assert len(matches)<=1
    return next(iter(matches),None)

def inspect(r,val,inventory):
    unseen=Counter()
    for c in r['output']:
        f=features(c)
        for k in keys:
            for x in f[k]:
                if k=='edge':words=(x[2],x[6])
                else:
                    wires=x if k=='circuit' else [x]
                    words=[v for _,slots in wires for _,t,v in slots]
                if val.casefold() in words:
                    unseen[k]+=1
                    if x not in inventory[k]:unseen['new_'+k]+=1
    return unseen

def grade(tag,reader,control,inventory,examples):
    raw=work/'control' if control else work
    outputs=json.loads((raw/(tag+'-'+reader+'.json')).read_text())
    result={}
    for (d,which,v,kind,q,r),a,b in zip((transfer.cases if control else cases)(),outputs[::2],outputs[1::2],strict=True):
        key=(which,d)
        counts=result.setdefault(key,Counter())
        identified=direction(d,v,b['text'])
        complete=b['valid'] and b['status']=='complete'
        hit=identified==kind and complete
        miss=identified is not None and identified!=kind and complete
        seen=inspect(b,v,inventory)
        if kind=='positive':
            first=(q,a['text'])
            previous=hit
        else:assert first==(q,a['text'])
        counts.update(updates=1,mentioned=int(v.casefold() in norm(b['text']).split()),correct=int(hit),
                      opposite=int(miss),unclassified=int(not (hit or miss)),both=int(kind=='negative' and hit and previous))
        for k in keys:
            novel=seen['new_'+k]>0
            counts['novel_'+k]+=int(novel)
            counts['hit_novel_'+k]+=int(hit and novel)
        if hit and seen['new_circuit']:
            examples.append((tag,reader,int(control),which,d,q,a['text'],r,b['text'],int(seen['new_wire']>0),int(seen['new_edge']>0)))
    for (which,d),counts in result.items():
        yield dict(tag=tag,reader=reader,phrasing='practice' if control else 'new',subject=which,domain=d,**counts)
if __name__=='__main__':
    with (work/'inventory.pkl').open('rb') as f:inventory=pickle.load(f)
    rows=[];examples=[]
    for tag in sys.argv[1:]:
        for reader in ('rvss','spacy-direct'):
            for control in [False,True]:
                if control and tag not in ('brief','scene1','scene4','scene8'):continue
                block=list(grade(tag,reader,control,inventory,examples))
                rows.extend(block)
                if reader=='rvss':
                    print(tag,block[0]['phrasing'],*[sum(b[k] for b in block) for k in ('mentioned','correct','opposite','both','novel_wire','hit_novel_wire','hit_novel_edge','hit_novel_circuit')])
    with (root/'meaning.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    with (work/'hits.csv').open('w') as f:
        csv.writer(f,lineterminator='\n').writerows(examples)
