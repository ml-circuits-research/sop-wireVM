"""Publish secondary development annotations without rewriting frozen targets."""
from collections import Counter
import csv,gzip,io,json,os
from judges import ROOT,engines,gateway,catalogue
from panel import replies
from semantic import DATA,digest,BOOK,annotate

def write_table(name,rows):
    out=io.StringIO()
    table=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    table.writeheader()
    table.writerows(rows)
    raw=out.getvalue().encode()
    assert raw.count(b'\n')==len(rows)+1<=1000
    path=DATA/name
    path.write_bytes(gzip.compress(raw,mtime=0))
    return dict(path=name,sha256=digest(raw),rows=len(rows))

def run():
    ballots=json.loads((ROOT/'panel-votes.json').read_text())
    blind=json.loads((ROOT/'direct-votes.json').read_text())
    group={v:k for k,v in replies().items()}
    data=catalogue()
    rows=[]
    for (src,sess,turn),r in data.items():
        text=r['text']
        (a,h),(b,k)=[blind[e][text] for e in engines]
        (left,p),(right,q)=[ballots[e][text] for e in engines]
        assert set(a)==set(b) and group[r['reference']]==r['original']
        scores={group[v]:a[v]+b[v] for v in a if v in group}
        original=r['original']
        status,allowed,denied=annotate(original,scores,left,right)
        rows.append(dict(source=src,session=sess,turn=turn,sha256=digest(text.encode()),
            original=original,reference_votes=scores[original],status=status,
            accepted_groups=' '.join(allowed),rejected_groups=' '.join(denied),
            group_votes=' '.join(sorted(k+'='+v for k,v in scores.items())),
            sonnet_choices=' '.join(left),luna_choices=' '.join(right),
            sonnet_request=h,luna_request=k,sonnet_full=p,luna_full=q))
    DATA.mkdir(exist_ok=True)
    shards=[write_table(f'dev-{i//999}.csv.gz',rows[i:i+999]) for i in range(0,len(rows),999)]
    with gzip.open(ROOT/'kind-dev.csv.gz','rt') as f:kinds=list(csv.DictReader(f))
    kind=write_table('kind-dev.csv.gz',kinds)
    stats=dict(split='dev',purpose='secondary semantic review only',book=digest(BOOK.read_bytes()),
        source_revision='751f0205a11a2fba9f7fc42aaa3b91cec4ad4a8f',models=[gateway.MODELS[e] for e in engines],
        rows=len(rows),unique=len({r['sha256'] for r in rows}),actions=Counter(r['status'] for r in rows),
        original_votes=Counter(r['reference_votes'] for r in rows),shards=shards,category_diagnostic=kind)
    (DATA/'manifest.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(stats['actions'])
if __name__=='__main__':run()
