"""Project immutable gold demonstrations onto the public state and re-execute every changed session."""
from shared import *
from multiprocessing import Pool
from collections import defaultdict
from wirevm.tools.editor import perception
from wirevm.teach.contracts import execute
from publish import publish
import sys

SOURCE=HERE/'dialogue/dataset.json'
FIELDS=[*HEADER,'input','example']
MODULE='assistant/editor-state-v1'
SPLITS=('train','dev','test')


def rewrite(ep,stats):
    # Compiling expert labels only. No reply text or future board is read by the runtime.
    # The original directed edge in the solved demonstration determines the missing endpoint.
    s=restore(ep[0]['state'])
    for i,r in enumerate(ep):
        vm=s.begin(r['syntax'],svg_version=renderer_version(r))
        calls=parse(r['calls'])
        if calls[-1].type=='tool.draw-ask-link' and calls[-1].get('problem')=='issue.which':
            final=next(x for x in ep[i+1:] if 'tool.dialog-reply ' not in x['calls'])
            edge,=parse(final['calls'])
            assert edge.type=='tool.draw-arrow'
            anchor=calls[-1].get('anchor')
            assert anchor in (edge.get('from'),edge.get('to'))
            field='to' if edge.get('from')==anchor else 'from'
            calls=parse(r['calls'].replace('problem=$issue.which','problem=$issue.'+field))
            stats['disambiguated.'+field]+=1
        if s.pending and calls[0].type=='tool.draw-arrow':
            edge,=calls
            field,anchor,_=s.pending
            assert edge.get('from' if field=='to' else 'to')==anchor
            do(vm,'complete-link',choice=edge.get(field))
            stats['completed.'+field]+=1
        else:
            execute(vm,calls)
        program=single(vm.trace)
        s=close(vm)
        assert single(vm.messages)==r['input']
        assert vm.response==r['response'] and (digest(vm.svg) if vm.svg else '')==r['svg_sha256']
        assert all(w.type.startswith(('draw.','talk.')) for w in vm.state)
        if program!=r['calls']:stats['changed_calls.'+r['split']]+=1
        if single(vm.state)!=r['state']:stats['changed_state.'+r['split']]+=1
        r.update(state=single(vm.state),calls=program,trace=single(vm.events),state_sha256=hash_scene(s))


def blocks(base):
    block=[]
    for group in dialogue_stream(base,SPLITS,WORK.parent/'dialogue'):
        block.append(group)
        if len(block)>=384:
            yield block
            block=[]
    if block:yield block


def part(block):
    buf=io.StringIO(newline='')
    writer=csv.writer(buf,lineterminator='\n')
    stats=Counter()
    for ep in block:
        for r in ep:
            current=single(perception(r['syntax'],int(r['turn'])*2,literal_parts=True))
            if current!=r['input']:
                # An older stream omitted individual literals inside a multi-token field.
                assert single(perception(r['syntax'],int(r['turn'])*2,literal_parts=False))==r['input']
                stats['regenerated_literals.'+r['split']]+=1
                r['input']=current
        changed=any('tool.draw-ask' in r['calls'] or ' draw.pending ' in r['state'] for r in ep)
        if changed:
            rewrite(ep,stats)
            stats['replayed']+=len(ep)
        for r in ep:
            if ' syntax.' in r['state'] or ' dialog.turn ' in r['state']:
                raise ValueError('prior utterance in state')
            writer.writerow([r[k] for k in FIELDS])
            stats['rows']+=1
    return buf.getvalue().encode(),stats


def build():
    base=json.loads(SOURCE.read_text())
    spec=json.loads(SOURCE.read_text())
    h=sha256()
    stats=Counter()
    tmp=WORK/'stream.partial'
    with gzip.open(tmp,'wb',compresslevel=1) as f, Pool(10) as workers:
        for i,(data,counts) in enumerate(workers.imap(part,blocks(base))):
            h.update(data)
            f.write(data)
            stats.update(counts)
            if i%200==0:print(stats,flush=True)
    spec['training'].update(stream=h.hexdigest(),input_contract='current-request-and-state',
        source_manifest=digest(SOURCE.read_text()),completion=digest(Path('schemas/tools/completion.sop').read_text()))
    spec.update(space=MODULE,projection=dict(sorted(stats.items())))
    spec['source_space']=base['space']
    text=json.dumps(spec,sort_keys=True,indent=2)+'\n'
    if SPEC.exists() and text!=SPEC.read_text():raise ValueError('unexpected dataset change')
    tmp.replace(WORK/'stream.csv.gz')
    SPEC.write_text(text)
    print(stats,h.hexdigest(),flush=True)


def save():
    # Store only the modified turns. Source remains immutable, including the context-only rows.
    base=json.loads(SOURCE.read_text())
    patches=defaultdict(list)
    for left,right in zip(dialogue_stream(base,SPLITS,WORK.parent/'dialogue'),episodes(SPLITS),strict=True):
        for a,b in zip(left,right,strict=True):
            assert all(a[k]==b[k] for k in FIELDS if k not in ('calls','state','state_sha256','trace','input'))
            if a!=b:patches[b['split']].append([b[k] for k in FIELDS])
    manifests={}
    for split,rows in patches.items():
        name=MODULE+'/'+split
        stamp=publish(name,FIELDS,rows)
        assert sum(1 for _ in records(name))==len(rows)
        manifests[split]=dict(manifest=stamp,rows=len(rows))
    SPEC.with_name('overlay.json').write_text(json.dumps(manifests,indent=2)+'\n')
    print(manifests)


if __name__=='__main__':
    assert STATE
    if '--publish' in sys.argv:save()
    else:build()
