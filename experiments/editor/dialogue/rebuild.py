"""Publish just the changed historical sessions and replay the frozen stream without either reader."""
from assemble import MODULE, FIELDS, sessions, publish, source
from shared import *
from heapq import merge
import sys

REPLACEMENT='migrated'
OVERLAY=SPEC.with_name('overlay.json')


def changed(episode):
    return any('tool.dialog-name ' in r['calls'] or 'tool.dialog-recall ' in r['calls'] for r in episode)


def publish_overlay():
    # Whole sessions preserve observations, history and any intervening board operations.
    rows=[]
    for group in sessions(WORK/'prior.csv.gz'):
        if any('tool.dialog-field ' in r['calls'] for r in group):
            rows.extend([[r[k] for k in FIELDS] for r in group])
    stamp=publish(MODULE+'/'+REPLACEMENT,FIELDS,rows)
    OVERLAY.write_text(json.dumps(dict(module=REPLACEMENT,manifest=stamp,rows=len(rows)),indent=2)+'\n')
    print(len(rows),stamp,flush=True)


def checked(name,stamp):
    d=MODULE+'/'+name
    raw=(Path('dataset')/d/'manifest.csv').read_bytes()
    if sha256(raw).hexdigest()!=stamp or gzip.decompress((DATA/d/'manifest.csv.gz').read_bytes())!=raw:
        raise ValueError(d)
    yield from records(d)


def ordered_rows(meta):
    assert [str(w) for w in PUBLIC]==[r['wire'] for r in checked('public',meta['public'])]
    patch=json.loads(OVERLAY.read_text())
    replacements=iter(checked(patch['module'],patch['manifest']))
    replaced=0
    for episode in source():
        substitute=changed(episode)
        for row in episode:
            if substitute:
                new=next(replacements)
                assert all(new[k]==row[k] for k in ('session','turn','text','split','source','example','syntax','svg_sha256'))
                row=new
                replaced+=1
            yield row
    assert next(replacements,None) is None and replaced==patch['rows']
    extra=[checked(k,v) for k,v in meta['manifests'].items() if k.startswith('talk-')]
    def position(r):
        return ('train','dev','test').index(r['split']),int(r['session'].rsplit('-',1)[1]),int(r['turn'])
    yield from merge(*extra,key=position)


def rebuild(install=False):
    meta=specification()
    tmp=WORK/'reconstruction.partial'
    h=sha256()
    chunk=io.StringIO(newline='')
    writer=csv.writer(chunk,lineterminator='\n')
    count=0
    with gzip.open(tmp,'wb',compresslevel=1) as out:
        def flush():
            payload=chunk.getvalue().encode()
            h.update(payload)
            out.write(payload)
            chunk.seek(0)
            chunk.truncate(0)
        for row in ordered_rows(meta):
            writer.writerow([row[k] for k in FIELDS])
            count+=1
            if count%512==0:flush()
        flush()
    if h.hexdigest()!=meta['training']['stream']:
        raise ValueError('The published modules do not reproduce the training and evaluation records.')
    if install:tmp.replace(WORK/'stream.csv.gz')
    else:tmp.unlink()
    print('Reconstructed',count,'rows',h.hexdigest(),flush=True)


if __name__=='__main__':
    if '--publish' in sys.argv:publish_overlay()
    rebuild('--install' in sys.argv)
