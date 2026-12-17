"""Canonical editor recipes. Rebuild and verify directly from a dataset checkout."""
import csv
import gzip
from heapq import merge
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
from collections import Counter

ROOT=Path(__file__).resolve().parents[3]
DATA=Path(os.environ.get('SOP_LLM_DATASET',ROOT.parent/'sop-llm-dataset'))/'dataset/assistant/editor-circuits-v1'
FIELDS='order split source session turn example paired_board initial_world text syntax calls'.split()
INDEX='source split part rows sha256 schema_sha256 menu_sha256'.split()
SPLITS=('train','dev','test')


def digest(raw):
    return sha256(raw).hexdigest()


def contracts():
    config=json.loads((ROOT/'worlds/editor/application.json').read_text())
    def stamp(files):
        h=sha256()
        for name in files:
            h.update((name+'\0'+digest((ROOT/name).read_bytes())+'\n').encode())
        return h.hexdigest()
    schema=['schemas/wirevm.sop',*('schemas/worlds/editor/'+k+'.sop' for k in config['schemas']),
            *('schemas/tools/'+k+'.sop' for k in config['tools']),
            'worlds/editor/modules.sop','worlds/editor/effects.sop','worlds/editor/state.sop','browser/effect-profile.mjs']
    menu=['worlds/editor/application.json',*('worlds/editor/'+k+'.sop' for k in config['catalogs']),
          'worlds/editor/domains.sop','worlds/editor/palette.csv','worlds/drawing/catalog.csv']
    return stamp(schema),stamp(menu+schema)


def line(values):
    out=io.StringIO()
    csv.writer(out,lineterminator='\n').writerow(values)
    data=out.getvalue().encode()
    if data.count(b'\n')!=1 or b'\r' in data:raise ValueError('A recipe occupies one physical line')
    return data


def metadata(root=DATA):
    schema,menu=contracts()
    index=root/'manifest.csv'
    spec=json.loads((root/'edition.json').read_text())
    if spec['manifest']!=digest(index.read_bytes()) or spec['schema']!=schema or spec['menu']!=menu:
        raise ValueError('Editor recipe contract or index changed')
    if root==DATA and spec!=json.loads(Path(__file__).with_name('source.json').read_text())['edition']:
        raise ValueError('Recipe edition differs from the pinned source')
    return spec


def rows(root=DATA,splits=SPLITS):
    """Stream the entire edition in original sequence order, checking every shard."""
    spec=metadata(root)
    parts={}
    with (root/'manifest.csv').open() as f:
        for m in csv.DictReader(f):
            source,split,part=m['source'],m['split'],m['part']
            paths=parts.setdefault((source,split),[])
            if not source.replace('-','').isalnum() or split not in SPLITS or part!=f'{len(paths):05}.csv.gz':
                raise ValueError(m)
            if (m['schema_sha256'],m['menu_sha256'])!=(spec['schema'],spec['menu']):raise ValueError(m)
            paths.append(m)
    def module(files):
        for m in files:
            path=root/m['source']/m['split']/m['part']
            with gzip.open(path,'rb') as fp:
                data=fp.read()
            lines=data.splitlines(keepends=True)
            if digest(data)!=m['sha256'] or lines[0]!=line(FIELDS) or not 1<=int(m['rows'])==len(lines)-1<=999:
                raise ValueError(path)
            for raw in lines[1:]:
                row=dict(zip(FIELDS,next(csv.reader([raw.decode()])),strict=True))
                if row['source']!=m['source'] or row['split']!=m['split']:raise ValueError(path)
                yield int(row.pop('order')),raw,row
    h=sha256(line(FIELDS))
    selected=set(splits)
    if not selected or not selected.issubset(SPLITS):raise ValueError('Unknown split')
    full=selected==set(SPLITS)
    seen=Counter()
    last=-1
    streams=(module(part) for (_,split),part in parts.items() if split in selected)
    for i,(at,raw,row) in enumerate(merge(*streams,key=lambda r:r[0])):
        if at<=last or (full and at!=i):raise ValueError('Broken sequence')
        seen[row['split']]+=1
        last=at
        if full:h.update(raw)
        yield raw,row
    if any(seen[split]!=spec['rows'][split] for split in selected):raise ValueError('Split size changed')
    if full and h.hexdigest()!=spec['stream']:raise ValueError('Changed recipe stream')


def groups(splits,root=DATA):
    current=[]
    for _,row in rows(root,splits):
        if row['split'] not in splits:continue
        if row['turn']=='0':
            if current:yield current
            current=[]
        if row['paired_board']=='1':row['paired_board']=True
        elif row['paired_board']=='0':row.pop('paired_board')
        else:raise ValueError('Unknown board marker')
        if not row['initial_world']:row.pop('initial_world')
        if (not current)!=('initial_world' in row) or int(row['turn'])!=len(current):
            raise ValueError('Incomplete session')
        if current and any(row[k]!=current[0][k] for k in ('split','source','session')):
            raise ValueError('Mixed session')
        current.append(row)
    if current:yield current


def rebuild(path):
    metadata()
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.partial')
    with tmp.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0,compresslevel=2) as out:
        out.write(line(FIELDS))
        for raw,_ in rows():out.write(raw)
    tmp.replace(path)
    print(path,metadata()['stream'])


if __name__=='__main__':rebuild(Path(sys.argv[1]))
