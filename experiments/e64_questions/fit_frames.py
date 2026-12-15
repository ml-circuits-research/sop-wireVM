"""Estimate an event-to-question table, with provenance and no test sources."""
import csv,gzip,hashlib,json,io,os,sys
from pathlib import Path
from collections import defaultdict
from survey import ROOT,WORK
from experiments.e37_planning.export import publish
from wirevm.tools.followup import ROLES
from experiments.e64_questions.assemble import build


def estimate(rows):
    grouped=defaultdict(lambda:defaultdict(set))
    examples={}
    across=defaultdict(lambda:defaultdict(set))
    for i,uid,j,n,key,x,article,form,v in rows:
        if not 0<=int(i)<120:
            raise ValueError('unexpected training module')
        family=(key,form,v)
        grouped[family][x].add(uid)
        examples.setdefault(family,[int(i),uid,int(j),int(n)])
        dimension=tuple(sorted(set(form.lower().split())&ROLES['dimension']))
        if '{x}' in form and dimension:
            across[key.split('|')[-1],dimension][x].add(uid)
    out=defaultdict(list)
    for (key,form,v),evidence in sorted(grouped.items()):
        count=len(set.union(*evidence.values()))
        role=key.split('|')[-1]
        if count<5 or role.startswith('pronoun:'):
            continue
        allowed={x for x,sources in evidence.items() if len(sources)>=2}
        dimension=tuple(sorted(set(form.lower().split())&ROLES['dimension']))
        if '{x}' in form and len(evidence)>=3 and dimension:
            allowed.update(x for x,sources in across[role,dimension].items() if len(sources)>=2 and x not in evidence)
        if allowed:
            out[key].append(dict(verb=v,form=form,support=count,example=examples[key,form,v],
                                 seen=sorted(evidence),allowed=sorted(allowed)))
    return {k:sorted(fs,key=lambda f:-f['support']) for k,fs in out.items()}


if __name__=='__main__':
    name='toolVSS/soda-event-questions-v1'
    if '--published' in sys.argv:
        base=Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset'/name
        expected=(ROOT.parents[1]/'dataset'/name/'manifest.csv').read_bytes()
        manifest=hashlib.sha256(expected).hexdigest()
        if gzip.decompress((base/'manifest.csv.gz').read_bytes())!=expected:
            raise ValueError('manifest mismatch')
        rows=[]
        for part in csv.DictReader(io.StringIO(expected.decode())):
            raw=gzip.decompress((base/part['part']).read_bytes())
            if hashlib.sha256(raw).hexdigest()!=part['sha256_uncompressed']:
                raise ValueError('evidence mismatch')
            header,*batch=csv.reader(io.StringIO(raw.decode()))
            rows.extend(batch)
    else:
        with (WORK/'links.csv').open() as f:
            header,*rows=csv.reader(f)
        manifest=publish(name,header,rows)
    frames=estimate(rows)
    (ROOT/'frames.json').write_text(json.dumps(frames,indent=2,sort_keys=True)+'\n')
    data=build(verify=False)
    WORK.mkdir(exist_ok=True,parents=True)
    (WORK/'toolVSS-e64.zip').write_bytes(data)
    report=dict(manifest=manifest,conversations=len(set(r[1] for r in rows)),rows=len(rows),
                keys=len(frames),frames=sum(map(len,frames.values())),bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest())
    print(report)
    (ROOT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
