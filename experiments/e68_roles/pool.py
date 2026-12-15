"""Join the two verified training modules. Several cues can describe the same turn."""
import csv,gzip,hashlib,json,os,io
from pathlib import Path
from collections import defaultdict
from fit_roles import ROOT,source


def pool():
    evidence=source()
    base=Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset/toolVSS/soda-continuation-roles-v1'
    manifest=gzip.decompress((base/'manifest.csv.gz').read_bytes())
    stats=json.loads((ROOT/'fit.json').read_text())
    assert hashlib.sha256(manifest).hexdigest()==stats['manifest']
    cases=defaultdict(set)
    n=0
    for part in csv.DictReader(io.StringIO(manifest.decode())):
        raw=gzip.decompress((base/part['part']).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==part['sha256_uncompressed']
        for r in csv.DictReader(io.StringIO(raw.decode())):
            uid=r['uid']
            rows=evidence[int(r['module'])].pop((uid,r['turn'],r['question_index']))
            (question,digest),={(q,d) for _,q,d in rows}
            cases[question,r['structure']].add((uid,digest))
            n+=1
    assert n==stats['positions'] and not any(evidence.values())
    table=defaultdict(dict)
    for (q,sig),pairs in cases.items():
        count=min(len({u for u,_ in pairs}),len({d for _,d in pairs}))
        if count>=2:
            table[q][sig]=count
    (ROOT/'pooled.json').write_text(json.dumps(table,sort_keys=True,indent=1)+'\n')
    print(n,'positions',len(table),'questions',sum(map(len,table.values())),'question/structure pairs')


if __name__=='__main__':
    pool()
