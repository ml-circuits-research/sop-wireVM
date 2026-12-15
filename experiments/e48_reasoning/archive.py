"""Immutable input manifest. All calls and outputs live in bounded compressed CSV parts."""
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path

from experiments.e37_planning.export import publish
from emotions import WORK,ROOT
from wirevm.corpus import multiline

DATA=Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset'
MIX='toolVSS/v2'
MODULES={'reason':'toolVSS/reasoning-v1','social':'toolVSS/followups-v1','fixtures':'toolVSS/catalog-inputs-v1'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(name):
    raw=(Path('dataset')/name/'manifest.csv').read_bytes()
    if gzip.decompress((DATA/name/'manifest.csv.gz').read_bytes())!=raw:
        raise ValueError('manifest mismatch '+name)
    return raw


def records(domain):
    entry,=[r for r in csv.DictReader(pin(MIX).decode().splitlines()) if r['domain']==domain]
    name=entry['module']
    manifest=pin(name)
    if entry['split']!='train' or entry['sha256_manifest']!=digest(manifest):
        raise ValueError('changed module '+name)
    n=0
    for part in csv.DictReader(manifest.decode().splitlines()):
        raw=gzip.decompress((DATA/name/part['part']).read_bytes())
        if digest(raw)!=part['sha256_uncompressed']:
            raise ValueError('checksum mismatch')
        for r in csv.DictReader(io.StringIO(raw.decode())):
            if entry['exclude_task'] and r['task']==entry['exclude_task']:
                continue
            n+=1
            yield r
    if n!=int(entry['training_rows']):
        raise ValueError('row count changed')


def fixtures():
    catalog,query,outputs={},{},{}
    for r in records('fixtures'):
        if r['type']=='record':
            catalog[r['key']]={k:r[k] for k in ('name','address','city')}
        elif r['type']=='query':
            query[r['key']]=multiline(r['syntax'])
        else:
            outputs[r['key']]=multiline(r['syntax'])
    return catalog,query,outputs


def package():
    replay=json.loads((ROOT/'replay.json').read_text())
    if replay['schema_accepted']!=replay['reason']+replay['social']:
        raise ValueError('missing SOP replay')
    original=list(csv.DictReader(pin('toolVSS/v1').decode().splitlines()))
    header=list(original[0])
    entries=[[entry[k] for k in header] for entry in original if entry['domain'] in ('memory','catalog')]
    raw=(WORK.parent/'e41/fixtures.json').read_bytes()
    if digest(raw)!=json.loads((ROOT.parent/'e41_route/fixtures.json').read_text())['sha256']:
        raise ValueError('changed fixtures')
    fixture=json.loads(raw)
    import random
    ids=list(range(len(fixture['catalog'])))
    random.Random(2001).shuffle(ids)
    selected=ids[:-100]
    fields=['name','address','city']
    answers={fixture['clarify']}
    samples=[]
    for i in selected:
        row=fixture['catalog'][i]
        samples.append(['record','k.'+str(i),*[row[k] for k in fields],''])
        answers.update(row[k]+'.' for k in ('address','city'))
    for tag in ('query','outputs'):
        for text,sop in fixture[tag].items():
            if tag=='query' or text in answers:
                samples.append([tag,text,'','','',sop.replace('\n',' ')])
    for domain,name in MODULES.items():
        if domain=='fixtures':
            keys,items=['type','key',*fields,'syntax'],samples
        else:
            with (WORK/(domain+'.csv')).open() as f:
                keys,*items=csv.reader(f)
            if len(items)!=replay[domain]:
                raise ValueError('wrong record count')
        sha=publish(name,keys,items)
        entries.append([domain,name,'train','',len(items),len(items),sha])
    target=Path('dataset')/MIX/'manifest.csv'
    target.parent.mkdir(parents=True,exist_ok=True)
    buf=io.StringIO()
    csv.writer(buf,lineterminator='\n').writerows([header,*entries])
    raw=buf.getvalue().encode()
    final=DATA/MIX/'manifest.csv.gz'
    final.parent.mkdir(parents=True,exist_ok=True)
    if final.exists() and gzip.decompress(final.read_bytes())!=raw:
        raise ValueError('version bump required')
    final.write_bytes(gzip.compress(raw,mtime=0))
    target.write_bytes(raw)
    print(digest(raw),{e[0]:len(list(records(e[0]))) for e in entries})


if __name__=='__main__':
    package()
