"""Verify the assignment upper bounds from per-state flags and training-state IDs."""
import argparse
import json
from collect import STORAGE,HERE,q
from addresses import report
from measure import ledger
from itertools import groupby

FIELDS=('dialogue','state','depth','original','offered','exact','corrected','matched','latest')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    check=parser.parse_args().verify
    path=HERE/'address-records.json'
    old=q.load(path) if check else {}
    result={}
    for split in ('train','dev','test'):
        proof=q.load(HERE/(split+'-addresses.json'))
        assert proof['design']==q.sha((HERE/'addresses.md').read_bytes())
        data=None
        if not check:
            blob=(STORAGE/(split+'-addresses.json')).read_bytes()
            assert q.sha(blob)==proof['sha256']
            data=[(uid,*r) for uid,steps in json.loads(blob) for r in steps]
        rows,result[split]=ledger('requested-roles-'+split,FIELDS,data,old.get(split))
        grouped=[]
        for uid,batch in groupby(rows,key=lambda r:r['dialogue']):
            items=[tuple(row[k] for k in FIELDS[1:]) for row in batch]
            assert [a[0] for a in items]==list(range(len(items)))
            assert all(0<=a[4]<=a[5]<=a[3]<=1 and 0<=a[7]<=a[6]<=a[1] for a in items)
            grouped.append((uid,items))
        assert len(rows)==q.load(HERE/(split+'.json'))['positions']
        totals=report(grouped)
        assert totals==proof['totals']
        if split!='train':
            prior=q.load(HERE/'results.json')[split]
            assert totals['any_offered']==prior['reachable']
            assert totals['strict_offered']==prior['strict_reachable']
        print(split,totals['strict_offered'],totals['strict_oracle'])
    if check:
        assert old==result
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
