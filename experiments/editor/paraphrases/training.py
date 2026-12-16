"""Overlay one approved wording on the real episode, then recompute the entire dialogue state through the VM."""
from collections import defaultdict
from shared import *

SPACE_WORDS='assistant/editor-wording-v1'
INDEX=Path('dataset')/SPACE_WORDS/'index.csv'

def alternatives(sources=None):
    index=INDEX.read_bytes()
    assert gzip.decompress((DATA/SPACE_WORDS/'index.csv.gz').read_bytes())==index
    for row in csv.DictReader(io.StringIO(index.decode())):
        module=row['module']
        if sources is not None and module.rsplit('/',1)[-1] not in sources:continue
        assert row['base_manifest']==fingerprint()
        manifest=(Path('dataset')/module/'manifest.csv').read_bytes()
        assert sha256(manifest).hexdigest()==row['manifest_sha256']
        assert manifest==gzip.decompress((DATA/module/'manifest.csv.gz').read_bytes())
        n=0
        for v in records(module):
            assert v['split']=='train' and v['writer']!=v['reviewer']
            assert module.endswith('/'+v['source']) and 1<=int(v['variant'])<=20
            yield v
            n+=1
        assert n==int(row['rows'])

def rerender(base,edits):
    start=restore(base[0]['state'])
    original=start
    suffix=()
    result=[]
    for i,row in enumerate(base):
        original,_=replay(original,row)
        alt=edits.get(i)
        current=dict(row)
        if alt:
            assert all(row[k]==alt[k] for k in ('source','split','session','turn','calls'))
            assert normalized(row['text'])!=normalized(alt['text'])
            current.update(text=alt['text'],syntax=alt['syntax'])
        vm=start.begin(current['syntax'],literal_parts=True,svg_version=2 if row['source'].startswith('studio-') else 1)
        current.update(state=single((*vm.state,*suffix)),input=single(vm.messages))
        for w in parse(current['calls']):vm.step(w)
        start=close(vm)
        assert start==original
        assert vm.response==row['response'] and single(vm.events)==row['trace']
        suffix=archive_suffix(vm,start,suffix)
        current.update(state_sha256=digest(single((*context(start),*suffix))))
        result.append(current)
    assert set(edits)<=set(range(len(base)))
    return result

def reordered_connections():
    """Replacement for training only. Its tool references belong to the new board."""
    meta=json.loads((SPEC.parent/'comparison'/'connection-order.json').read_text())
    assert V2 and meta['base']==fingerprint() and meta['split']=='train'
    module=meta['module']
    manifest=(Path('dataset')/module/'manifest.csv').read_bytes()
    assert sha256(manifest).hexdigest()==meta['manifest']
    assert gzip.decompress((DATA/module/'manifest.csv.gz').read_bytes())==manifest
    by_session={}
    for r in records(module):
        assert r['source']=='studio-connections' and r['split']=='train' and r['turn']=='0'
        assert r['session'] not in by_session
        by_session[r['session']]=r
    assert len(by_session)==meta['replacement_rows']
    return by_session


def rebind(base,edits,boards):
    if boards is None or base[0]['source']!='studio-connections':return base,edits
    old,=base
    new=boards.pop(old['session'])
    assert all(old[k]==new[k] for k in ('source','session','turn','split','text','syntax'))
    if edits:
        assert set(edits)=={0} and edits[0]['calls']==old['calls']
        edits={0:dict(edits[0],calls=new['calls'])}
    return [new],edits


def training_episodes(variant=1,sources=None,*,changed_only=False,reorder_connections=False):
    """One pass at a chosen variant number. Untouched context turns are not counted as new examples."""
    if not V2 or not 1<=variant<=20:raise ValueError('select an editor-v2 training variant from 1 to 20')
    changed=defaultdict(dict)
    for r in alternatives(sources):
        if int(r['variant'])!=variant:continue
        edits=changed[(r['source'],r['session'])]
        assert int(r['turn']) not in edits
        edits[int(r['turn'])]=r
    boards=reordered_connections() if reorder_connections else None
    for base in episodes(('train',)):
        edits=changed.pop((base[0]['source'],base[0]['session']),None)
        base,edits=rebind(base,edits,boards)
        if edits:yield rerender(base,edits)
        elif not changed_only:yield base
    assert not changed and not boards
