import json,re
from collections import defaultdict
from extract import work,base,root
def collect():
    vocab=json.loads((base/'models/vsa-scale/vocab.json').read_text())
    leads={r[0].lower():r for r in map(json.loads,open(work/'leads.jsonl')) if r[1].startswith(('A ','An ')) and len(r[1].split())<=16}
    edges=defaultdict(dict)
    for r in map(json.loads,open(work/'edges.jsonl')):
        rel,a,b,s,w,uri,license,d=r
        if license!='cc:by/4.0' or a not in leads or a not in vocab or a in b.split() or not all(x in vocab for x in b.split()):continue
        if w<2 or len(b.split())>2:continue
        edges[a].setdefault(b,r)
    return leads,edges
if __name__=='__main__':
    leads,edges=collect()
    print(' '.join(k for k in sorted(edges) if len(edges[k])>=3))
