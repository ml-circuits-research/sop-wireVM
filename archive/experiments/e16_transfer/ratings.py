"""Evaluate alternate score rules on exactly the same candidate sets and histories."""
from pathlib import Path
import json,csv,hashlib,re,sys
root=Path(__file__).parent
if __name__=='__main__':
    data=root/'polarity'
    inputs=json.loads((root/'rvss-inputs.json').read_text())
    replies=json.loads((data/'fresh-search.json').read_text())
    file=data/'options.csv'
    def digest(u,o):
        return hashlib.sha256((u['user']+'\n'+o['text']).encode()).hexdigest()
    if len(sys.argv)>1:
        # One rating for each alternative in the recorded order, plus any exact literal checks.
        groups=sys.argv[1].split()
        with file.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['turn','option','verdict','sha256'])
            for i,(u,r,labels) in enumerate(zip(inputs,replies,groups,strict=True),1):
                for j,(o,k) in enumerate(zip(r['search']['options'],labels,strict=True)):
                    if u['group']=='exact':
                        k='n' if re.findall('[a-z0-9]+',o['text'].lower())==[u['criterion'].lower()] else 'x'
                    w.writerow([i,j,dict(n='natural',a='awkward',x='wrong')[k],digest(u,o)])
    else:
        with file.open() as f:ratings=iter(list(csv.DictReader(f)))
        for i,(u,r) in enumerate(zip(inputs,replies,strict=True),1):
            for j,o in enumerate(r['search']['options']):
                g=next(ratings)
                assert int(g['turn'])==i and int(g['option'])==j and g['sha256']==digest(u,o)
                o['rating']=g['verdict']
            r.update(group=u['group'],input=u['input'])
        assert next(ratings,None) is None
        print(json.dumps(replies))
