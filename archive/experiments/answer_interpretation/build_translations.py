"""Estimate the response alphabet with system calls as the sole source of values."""
from pathlib import Path
import argparse
import csv
import io
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import json
import os
from collections import Counter

import torch
import collect_actions as c
from score_actions import q
from wirevm.tools.answer_interpretation import Associations,form

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['VTEMP'])
PLAN=q.sha((HERE/'protocol.md').read_bytes())
TABLES=HERE/'tables.json'


def dump(table):
    buf=io.BytesIO()
    with ZipFile(buf,'w') as archive:
        def write(name,header,rows):
            output=io.StringIO(newline='')
            writer=csv.writer(output,lineterminator='\n')
            writer.writerow(header)
            writer.writerows(rows)
            archive.writestr(ZipInfo(name),output.getvalue(),compress_type=ZIP_DEFLATED)
        write('associations.csv',('phrase','value','hits','total'),
              [(' '.join(p),*t) for p,t in sorted(table.entries.items())])
        write('usage.csv',('role','value','count'),[(*k,n) for k,n in sorted(table.uses.items())])
    return buf.getvalue()


def restore(data):
    with ZipFile(io.BytesIO(data)) as archive:
        def read(name):
            return csv.DictReader(io.StringIO(archive.read(name).decode('utf-8')))
        entries={tuple(r['phrase'].split()):(r['value'],int(r['hits']),int(r['total']))
                 for r in read('associations.csv')}
        uses=Counter({(r['role'],r['value']):int(r['count']) for r in read('usage.csv')})
    return Associations(entries,uses)


def examples(exclude):
    for uid,turns in c.p.ds.items():
        if c.p.side(uid)==exclude:
            continue
        msgs=[]
        for i,(text,op) in enumerate(turns):
            if op:
                yield msgs,op[1]
                break
            if not i%2:
                msgs.append((text,c.p.syntax[text]))


def load(name):
    report=q.load(TABLES)
    assert report['protocol']==PLAN
    b=(STORE/(str(name)+'.zip')).read_bytes()
    assert q.sha(b)==report[str(name)]['sha256']
    return restore(b)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify-initial',action='store_true')
    initial=cli.parse_args().verify_initial
    torch.set_num_threads(1)
    c.init('train')
    report=dict(protocol=q.sha((HERE/'initial-protocol.md').read_bytes()) if initial else PLAN,parent=q.sha((c.HERE/'train.json').read_bytes()))
    for name,exclude in (('0',0),('1',1),('full',None)):
        table=Associations.learn(examples(exclude),initial=initial)
        b=dump(table)
        copy=restore(b)
        assert copy.entries==table.entries and copy.uses==table.uses and dump(copy)==b
        if not initial:
            (STORE/(name+'.zip')).write_bytes(b)
        report[name]=dict(size=len(b),sha256=q.sha(b),pairs=len(table.entries),
                          forms=Counter(form(x[0]) for x in table.entries.values()),
                          dialogues=sum(c.p.side(uid)!=exclude for uid in c.p.ds))
        print(name,report[name],flush=True)
    if initial:
        assert q.load(HERE/'initial-counts.json')==report
    else:
        TABLES.write_text(json.dumps(report,indent=2)+'\n')
