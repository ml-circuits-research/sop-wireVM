"""Turn independently sampled situations into verified demonstrations. Hold speaker, role and value apart."""
from shared import *
from sessions import all_cases,SIZES,board
from multiprocessing import Pool
from collections import defaultdict
from publish import publish
import sys

BASE=HERE/'state/dataset.json'
FIELDS=[*HEADER,'input','example']
MODULE='assistant/editor-reference-v1'


def program(vm,g):
    if g.op=='select':
        do(vm,'select',target=obj(vm,g.value))
        return
    def invoke(name,**kw):
        return do(vm,'dialog-'+name,**kw)
    if g.op=='choose':
        person,slot=invoke('pick',choice=literal(vm,g.word))
    else:
        if g.op=='named':
            person,=invoke('find',mention=literal(vm,g.word))
        elif g.word:
            person,_=invoke('resolve',mention=literal(vm,g.word))
        else:
            owner,_,rel=g.key.partition('/')
            person='party.'+owner
            if rel:
                person,=invoke('relate',parent=person,role=literal(vm,rel),kind='kind.'+g.category)
        slot,=invoke('field',subject=person,field='field.'+g.field)
    if g.word and vm.before.world.path(vm.wmem[person].get('key'))!=g.key:raise ValueError((g,vm.wmem[person]))
    if g.op in ('write','correct'):
        invoke(g.op,address=slot,value=literal(vm,g.value))
    else:
        finding,=invoke('read',address=slot)
        invoke('report',finding=finding)


def run(case,initial=None):
    split,source,uid,steps=case
    session=Session.start(Canvas.initial(board(uid) if initial is None else initial))
    out=[]
    expected={}
    for turn,g in enumerate(steps):
        sop=syntax[g.text]
        original=session
        vm=session.begin(sop)
        try:program(vm,g)
        except Refused as exc:
            raise ValueError((uid,g,sop,str(exc))) from exc
        calls=single(vm.trace)
        session=close(vm)
        if g.op=='select':
            assert session.scene.get(session.focus).label==g.value and session.world==original.world
        else:
            assert (session.scene,session.focus)==(original.scene,original.focus)
            if g.op in ('write','correct'):
                expected[g.key,g.field]=(g.value,turn*2)
            elif g.key=='*':
                assert vm.response.endswith('?') and set(map(session.world.path,session.world.clarification[1]))=={
                    k for (k,f) in expected if f==g.field}
            elif g.key=='?':
                assert vm.response=='I don’t know that yet.'
            else:
                at=expected[g.key,g.field]
                assert g.value==at[0] and vm.response==g.value+'.'
                finding=next(w for w in vm.events if w.type=='dialog.finding')
                assert (session.world.path(finding.get('subject')),finding.get('field'),int(finding.get('turn')))==(g.key,g.field,at[1])
                assert not session.world.clarification
        assert {(session.world.path(k),f):(v.value,v.turn) for (k,f),v in session.world.current().items()}==expected
        out.append([split,source,uid,str(turn),g.text,sop,single(vm.state),calls,single(vm.events),vm.response,
                    hash_scene(session),digest(vm.svg) if vm.svg else '',single(vm.messages),'base'])
    return out


def compile_situations():
    global syntax
    syntax={}
    reader=[]
    with gzip.open(WORK/'readings.csv.gz','rt') as stream:
        for t,first,version,backup,other in csv.reader(stream):
            sop=' || '.join(single(parse(v)) for v in (first or backup).split(' || '))
            if not first:reader.append([t,version,'missing syntax',other,sop])
            syntax[t]=sop
    cases=list(all_cases())
    assert not any(reserved(g.text) for s,_,_,goals in cases if s=='train' for g in goals),{
        g.text for s,_,_,goals in cases if s=='train' for g in goals if reserved(g.text)}
    count=Counter()
    tmp=WORK/'situations.partial'
    with gzip.open(tmp,'wt',compresslevel=1) as f, Pool(8) as pool:
        writer=csv.writer(f,lineterminator='\n')
        for j,rows in enumerate(pool.imap(run,cases,chunksize=16)):
            count[rows[0][0]]+=len(rows)
            writer.writerows(rows)
            if j%5000==0:print(j,count,flush=True)
    tmp.replace(WORK/'situations.csv.gz')
    with gzip.open(WORK/'reader-errors.csv.gz','wt') as f:
        csv.writer(f,lineterminator='\n').writerows(reader)
    print('total',count,'reader problems',len(reader),flush=True)


def migrate(episode):
    """Use the current literal to replace the three legacy forms of colour inquiry."""
    if not any('tool.dialog-resume ' in r['calls'] for r in episode):return
    s=restore(episode[0]['state'])
    for row in episode:
        if 'tool.dialog-resume ' not in row['calls']:
            s,_=replay(s,row)
            continue
        vm=s.begin(row['syntax'],svg_version=renderer_version(row))
        mentions=[w for w in vm.messages if w.type=='vm.value' and w.get('text').casefold() in ('it','its')]
        pronoun,=mentions
        person,_=do(vm,'dialog-resolve',mention=pronoun.id)
        slot,=do(vm,'dialog-field',subject=person,field='field.colour')
        answer,=do(vm,'dialog-read',address=slot)
        do(vm,'dialog-report',finding=answer)
        row['calls']=single(vm.trace)
        s=close(vm)
        row['trace']=single(vm.events)
        assert s.world.topic==vm.wmem[person].get('key')
        assert single(vm.state)==row['state'] and hash_scene(s)==row['state_sha256'] and vm.response==row['response']


def merge():
    base=json.loads(BASE.read_text())
    out=json.loads(BASE.read_text())
    counts=Counter()
    h=sha256()
    tmp=WORK/'stream.partial'
    additions=defaultdict(list)
    versions={}
    with gzip.open(tmp,'wb',compresslevel=1) as f:
        buf=io.StringIO(newline='')
        w=csv.writer(buf,lineterminator='\n')
        def flush():
            data=buf.getvalue().encode()
            h.update(data)
            f.write(data)
            buf.seek(0)
            buf.truncate()
        for ep in dialogue_stream(base,('train','dev','test'),WORK.parent/'state'):
            migrate(ep)
            for r in ep:
                row=[r[k] for k in FIELDS]
                if 'tool.dialog-resolve ' in r['calls']:
                    additions['migrated'].append(row)
                    counts['migrated']+=1
                w.writerow(row)
            if buf.tell()>2**20:flush()
        assert counts['migrated']==2982
        with gzip.open(WORK/'situations.csv.gz','rt') as stream:
            for row in csv.reader(stream):
                split,source=row[:2]
                additions[source].append(row)
                counts[split+'.turns']+=1
                counts[split+'.sessions']+=int(row[3]=='0')
                out['by_source'].setdefault(source,{}).setdefault(split,0)
                out['by_source'][source][split]+=1
                w.writerow(row)
                if buf.tell()>2**20:flush()
        flush()
    for split,n in SIZES.items():
        assert counts[split+'.sessions']==n
        for kind in ('turns','sessions'):
            out['counts'][split+'.'+kind]+=counts[split+'.'+kind]
            out['counts'][split+'.additional_'+kind]+=counts[split+'.'+kind]
    for name,rows in additions.items():
        versions[name]=dict(manifest=publish(MODULE+'/'+name,FIELDS,rows),rows=len(rows))
    with gzip.open(WORK/'reader-errors.csv.gz','rt') as stream:
        errors=list(csv.reader(stream))
    if errors:
        versions['reader-errors']=dict(manifest=publish(MODULE+'/reader-errors',
            ['text','reader','problem','alternate','syntax'],errors),rows=len(errors))
    out['training'].update(stream=h.hexdigest(),parent=digest(BASE.read_text()),
        references=digest(Path('schemas/tools/references.sop').read_text()),
        grammar=digest(Path('worlds/editor/references.sop').read_text()))
    for k in ('additional_calls','text_diagnostic','manifests','projection','replayed','reader_errors'):
        out.pop(k,None)
    out.update(source_space=base['space'],space=MODULE,modules=versions,references=counts)
    text=json.dumps(out,sort_keys=True,indent=2)+'\n'
    if SPEC.exists():assert SPEC.read_text()==text
    SPEC.write_text(text)
    tmp.replace(WORK/'stream.csv.gz')
    print(h.hexdigest(),counts,out['counts'],flush=True)


if __name__=='__main__':
    assert REFERENCES
    if '--merge' in sys.argv:merge()
    else:compile_situations()
