"""Measure representational coverage. Uses training and development only."""
from collections import Counter, defaultdict
from urllib.parse import unquote
import json,re
import numpy as np
from report import OUT,R,BASE,save,DEST
from recipes import batches

def role_coverage():
    """Verify that every learned role in the graph is available from training."""
    bank=R/'bank'
    with np.load(DEST/'typed/wire.npz',allow_pickle=False) as data:
        counts=data['lens']
        wire=data['wire']
        dev=data['dev']
        edges=np.fromfile(bank/'edge',dtype='<u4').reshape(-1,2)
        offsets=np.fromfile(bank/'starts',dtype='<u4')
        pos=np.repeat(dev,counts)
        seen=np.zeros(len(offsets)-1,dtype=bool)
        seen[1:json.loads((bank/'verified.json').read_text())['config']['constants']+1]=True
        seen[wire[~pos]]=True
        local=edges[np.repeat(seen,np.diff(offsets).astype(int)),1]
        train=set(map(int,local))
        all_roles=set(map(int,edges[:,1]))
        return dict(roles=len(all_roles),train=len(train),only_dev=sorted(all_roles-train))

def terms():
    train=Counter()
    dev=Counter()
    stamps=json.loads((DEST/'typed/menu.json').read_text())['stamps']
    for section in batches('typed',stamps,Counter()):
        for session in section:
            for row in session:
                if row.get('example')=='context':continue
                n=row['calls'].count('tool.dialog-relate ')+row['calls'].count('tool.frame-link ')
                if not n:continue
                roles=re.findall(r'tool\.(?:dialog-relate|frame-link) [^\n]*?role=\$literal\.([^\s]+)',row['calls'])
                assert len(roles)==n,row['calls']
                for term in roles:
                    (train if row['split']=='train' else dev)[term]+=1
    return train,dev

def details(train,dev):
    vocabulary=json.loads((BASE/'packed.json').read_text())['host']['book']['talk-role-types']
    by_model={}
    for mode in ('toolVSS','wireVSS'):
        rows=map(json.loads,(R/(mode+'-own.jsonl')).open())
        stats=defaultdict(Counter)
        by_term=defaultdict(Counter)
        for r in rows:
            if r['domain']!='dialog' or r['altered']:continue
            first=r['gold_calls'][0]
            if first['type']!='tool.frame-link':continue
            term=first['args']['role'].removeprefix('literal.')
            assert dev[term]
            declared=vocabulary.get(unquote(term.replace('_','%')).casefold())
            source=('seen' if term in train else 'unseen')+('/unambiguous' if declared else '/absent')
            for c in [stats[source],by_term[term]]:
                c['total']+=1
                c['success']+=int(r['ok'])
                if not r['ok']:
                    c[(r['first'] or [0,0,'same_program'])[2]]+=1
                    c['same_response']+=int(r['response']==r['gold_response'])
        by_model[mode]=dict(groups=stats,most_missed=[dict(term=k,train=train[k],dev=dev[k],**v)
            for k,v in sorted(by_term.items(),key=lambda x:x[1]['success']-x[1]['total'])[:10]])
    return by_model

def main():
    roles=role_coverage()
    print('message roles',roles,flush=True)
    a,b=terms()
    print('training/dev',len(a),len(b),a.total(),b.total(),flush=True)
    assert a and b
    d=details(a,b)
    save(OUT/'role-coverage.json',dict(message_roles=roles,training_roles=len(a),development_roles=len(b),
         training_links=a.total(),development_links=b.total(),models=d))
    for name,model in d.items():print(name,model['groups'],model['most_missed'][:2])
if __name__=='__main__':main()
