"""Count on the training split. No domain-specific anchors, manual labels or post-call speech."""
import csv
import io
import json
from pathlib import Path
import os
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from multiprocessing import get_context

from binder import side
from freeze_entry import source,read,load,sha,HERE as ENTRY,MODEL as TABLE
from wirevm.tools.contract_grounding import Relations,Votes
from wirevm.tools.discourse import contracts

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ['RDATA'])
PLAN = sha((HERE/'protocol.md').read_bytes())
MODEL = DATA/'contract-relations.zip'


def witnesses(item):
    n,turns = item
    last = None
    prefix = []
    events = []
    for t,call in turns:
        if call:
            method,args,_ = call
            if method[0]!=last:
                choices = match.candidates(prefix,methods[method])
                events.append((choices,args))
            last = method[0]
            prefix = []
        else:
            prefix.append((t,syntax[t],None))
    return side(n),events


def store(votes,path):
    rows = list(votes.rows())
    with ZipFile(path,'w') as z:
        for i in range(0,len(rows),999):
            buffer = io.StringIO(newline='')
            writer = csv.writer(buffer,lineterminator='\n')
            writer.writerow(('relation','role','half','correct','votes'))
            writer.writerows(rows[i:i+999])
            assert buffer.getvalue().count('\n')<=1000
            z.writestr(ZipInfo(f'counts-{i//999:03}.csv'),buffer.getvalue(),compress_type=ZIP_DEFLATED)
    assert list(Votes.load(path).rows())==rows
    return rows


def learn():
    global syntax,match,methods
    schema,series = source('train')
    syntax,meta = read(series)
    assert meta==load(ENTRY/'table.json')['reader']
    methods = {c.name:c for c in contracts(schema)}
    match = Relations(schema)
    votes = Votes()
    count = 0
    with get_context('fork').Pool(12) as pool:
        for half,events in pool.imap(witnesses,series,chunksize=24):
            votes.observe(half,events)
            count += len(events)
    rows = store(votes,MODEL)
    labels = sorted({k for c in methods.values() for k in c.required+c.optional})
    report = dict(protocol=PLAN,dialogues=len(series),calls=count,reader=meta,roles=labels,
                  relations=len(votes.counts),votes=sum(r[-1] for r in rows),
                  bytes=MODEL.stat().st_size,sha256=sha(MODEL.read_bytes()))
    (HERE/'counts.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['dialogues'],count,report['votes'],report['relations'],report['bytes'])
    for relation in sorted(votes.counts):
        print(relation,votes.support(relation,None))


if __name__=='__main__':
    learn()
