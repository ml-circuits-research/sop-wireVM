"""Reconstruct the reference edition with no reader, generator, model, or network access."""
from shared import *
from heapq import merge
from collections import defaultdict
from multiprocessing import Pool
import subprocess,sys

def published(meta,name):
    entry=meta['modules'][name]
    module=meta['space']+'/'+name
    manifest=(Path('dataset')/module/'manifest.csv').read_bytes()
    assert sha256(manifest).hexdigest()==entry['manifest']
    assert gzip.decompress((DATA/module/'manifest.csv.gz').read_bytes())==manifest
    n=0
    for r in records(module):
        n+=1
        yield r
    assert n==entry['rows']


def additions(meta):
    def key(r):
        return ('train','dev','test').index(r['split']),int(r['session'].split('-')[-1]),int(r['turn'])
    yield from merge(*(published(meta,m) for m in meta['modules'] if m.startswith('talk-')),key=key)


def verify_block(block):
    text=io.StringIO()
    print(single(PUBLIC),file=text)
    for line in block:
        print(line['state'],line['input'],line['trace'],file=text)
    proc=subprocess.run(['node',str(HERE/'validate.mjs')],input=text.getvalue(),text=True,capture_output=True)
    if proc.returncode:raise ValueError(proc.stderr[:620])
    return len(block)


def validate():
    meta=specification()
    def blocks():
        current=[]
        for rows in (published(meta,'migrated'),additions(meta)):
            for r in rows:
                current.append(r)
                if len(current)>=1024:
                    yield current
                    current=[]
        if current:yield current
    with Pool(6) as workers:n=sum(workers.imap(verify_block,blocks()))
    print(n,'schema checks OK',flush=True)
    return n


def reconstruct():
    meta=specification()
    fields=meta['training']['columns']
    base=HERE/'state/dataset.json'
    assert digest(base.read_text())==meta['training']['parent']
    replacements=iter(published(meta,'migrated'))
    def rows():
        for episode in dialogue_stream(json.loads(base.read_text()),('train','dev','test'),WORK.parent/'state'):
            for r in episode:
                if 'tool.dialog-resume ' in r['calls']:
                    old=r
                    r=next(replacements)
                    assert all(r[k]==old[k] for k in fields if k not in ('calls','trace'))
                yield r
        assert next(replacements,None) is None
        yield from additions(meta)
    tmp=WORK/'reconstructed.partial'
    h=sha256()
    counts=Counter()
    texts=defaultdict(set)
    inputs=defaultdict(set)
    prompts=Counter()
    sessions=defaultdict(set)
    with gzip.open(tmp,'wb',compresslevel=1) as out:
        buf=io.StringIO()
        writer=csv.writer(buf,lineterminator='\n')
        def flush():
            payload=buf.getvalue().encode()
            out.write(payload)
            h.update(payload)
            buf.seek(0)
            buf.truncate()
        for r in rows():
            assert ' syntax.' not in r['state'] and ' dialog.turn ' not in r['state']
            assert 'tool.dialog-resume ' not in r['calls']
            split=r['split']
            counts[split if r['example']!='context' else 'context']+=1
            if split=='train':texts[split].add(normalized(r['text']))
            if r['source'].startswith('talk-reference-'):
                if r['turn']=='0':session=[]
                session.append(normalized(r['text']))
                if 'tool.dialog-resolve ' in r['calls']:
                    inputs[split].add(normalized(r['text']))
                    prompts[split]+=1
                if 'tool.dialog-report ' in r['calls']:
                    sessions[split].add(digest('\n'.join(session)))
            writer.writerow([r[k] for k in fields])
            if buf.tell()>2**20:flush()
        flush()
    if h.hexdigest()!=meta['training']['stream']:raise ValueError('stream mismatch')
    if '--install' in sys.argv:tmp.replace(WORK/'stream.csv.gz')
    else:tmp.unlink()
    out=dict(stream=h.hexdigest(),rows=counts,reference_turns=prompts,
        distinct_reference_texts={s:len(v) for s,v in inputs.items()},
        test_reference_texts_seen=len(inputs['test']&texts['train']),
        test_prefixes_through_report_seen=len(sessions['test']&sessions['train']),
        invalid_readings=len(list(published(meta,'reader-errors'))))
    print(out,flush=True)
    return out


if __name__=='__main__':
    assert REFERENCES
    report=reconstruct()
    report['schema_checked']=validate()
    SPEC.with_name('verification.json').write_text(json.dumps(report,indent=2)+'\n')
