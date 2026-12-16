"""Generate new modules against the public editor. Reject incomplete sessions instead of repairing traces."""
from collections import defaultdict
from multiprocessing import get_context
from traces import *
from revision_clients import examples, EDGES
from wirevm.tools.editor_scene import dimensions, OFFSETS, BOOK
from freeze import validate, publish


def board(case,*,edge_order=None):
    s=Canvas.initial([(x,'blue') for x in case.scene[:5]])
    if case.domain=='connections':
        centre=case.turns[0][2]
        targets=case.scene[5:]
        ids={o.label:o.id for o in s.nodes()}
        xy={centre:(0,0),**{k:(960,600*(j-1)) for j,k in enumerate(targets)}}
        s=replace(s,objects=tuple(replace(o,x=xy.get(o.label,(1600,0))[0],y=xy.get(o.label,(1600,0))[1])
                                   for o in s.objects))
        order=targets if edge_order is None else edge_order
        assert sorted(order)==sorted(targets)
        for name in order:
            s,_=s.add('edge','',start=ids[centre],end=ids[name])
    if case.domain=='layouts':
        s=replace(s,objects=tuple(replace(o,x=1800*j,y=180*j) for j,o in enumerate(s.nodes())))
    return s


def command(v,op,*args):
    original=v.scene
    def ref(x):
        literal(v,x)
        return obj(v,x,'node')
    def number(n):return literal(v,str(n))
    if op in ('layout','all'):
        axis,*labels=args
        if op=='layout':
            ids=[ref(x) for x in labels]
            pair,=do(v,'pair',first=ids[0],second=ids[1])
            for k in ids[2:]:
                pair,=do(v,'include',selection=pair,member=k)
        else:
            ids=[o.id for o in original.nodes()]
            pair,=do(v,'all',revision=v.revision)
        assert list(v.unpack(pair))==ids
        do(v,'layout',members=pair,axis='p.'+axis)
        assert all(v.scene.get(o.id)==o for o in original.objects if o.id not in ids)
        assert len({(v.scene.get(k).x,v.scene.get(k).y) for k in ids})==len(ids)
    elif op in ('at','box','shift','stretch','font'):
        name,*changes=args
        k=ref(name)
        before=original.get(k)
        x,y=before.x,before.y
        w,h,font=dimensions(before)
        if op in ('box','at'):
            x,y=changes[:2]
            do(v,'at',target=k,x=number(x),y=number(y))
            if op=='box':
                w,h=changes[2:]
                do(v,'dimensions',target=k,width=number(w),height=number(h))
        elif op=='font':
            font,=changes
            paint(v,k,'font',str(font))
        elif op=='shift':
            for d,n in changes:
                do(v,'shift',target=k,direction='p.'+d,distance=number(n))
                x+=n*(int(d=='right')-int(d=='left'))
                y+=n*(int(d=='down')-int(d=='up'))
        else:
            for d,f,n in changes:
                do(v,'stretch',target=k,change=f'p.{d}.{f}',distance=number(n))
                step=n if d in ('wider','taller') else -n
                if d in ('wider','narrower'):
                    w+=step
                    x+=int((step*(int(f=='left')-int(f=='right'))+1)//2)
                else:
                    h+=step
                    y+=int((step*(int(f=='top')-int(f=='bottom'))+1)//2)
        now=v.scene.get(k)
        assert (now.x,now.y)==(x,y)
        assert dimensions(now)[2]==font
        if op!='font':assert dimensions(now)[:2]==(w,h)
        assert all(v.scene.get(o.id)==o for o in original.objects if o.id!=k)
    elif op in ('new','shape'):
        name,shape=args
        if op=='new':
            do(v,'node',name=literal(v,name))
            k=v.focus
        else:k=ref(name)
        if op!='new' or shape!='rounded':
            paint(v,k,'shape',shape)
        assert v.scene.get(k).shape==shape and v.scene.get(k).label==name
    elif op=='connect':
        link(v,ref(args[0]),ref(args[1]))
    elif op in EDGES:
        src,dest,*rest=args
        a,b=ref(src),ref(dest)
        e,=[o for o in original.objects if (o.start,o.end)==(a,b)]
        if op in ('label','style'):
            paint(v,e.id,op,rest[0])
            want=replace(e,**{op:rest[0]})
        elif op=='delete':
            do(v,'delete',target=e.id)
            want=None
        elif op=='reverse':
            do(v,'reverse',edge=e.id)
            want=replace(e,start=b,end=a)
        elif op=='redirect':
            do(v,op,edge=e.id,to=ref(rest[0]))
            want=replace(e,end=ref(rest[0]))
        elif op=='reconnect':
            do(v,op,edge=e.id,start=ref(rest[0]))
            want=replace(e,start=ref(rest[0]))
        elif op in ('tip','tail'):
            do(v,'set',target=e.id,property='p.'+op,value='p.'+rest[0])
            want=replace(e,**{op:{'right':0,'bottom':90,'left':180,'top':270}[rest[0]]})
        elif op=='bend':
            d,n=rest
            do(v,op,edge=e.id,direction='p.'+d,distance=number(n))
            one,two=original.get(a),original.get(b)
            xy=((one.x+two.x)//2,(one.y+two.y)//2+(n if d=='down' else -n))
            want=replace(e,route='%d,%d'%xy)
        assert v.scene.objects==tuple(want if o==e else o for o in original.objects if want or o!=e)
    elif op=='names':
        for role,name in zip(('user','assistant'),args,strict=True):
            do(v,'dialog-name',owner='p.'+role,name=literal(v,name))
        assert {k:n for k,n,_ in v.names}==dict(zip(('user','assistant'),args))
    elif op=='recall':
        do(v,'dialog-recall',owner='p.'+args[0])
        assert v.response==dict((k,n) for k,n,_ in v.names)[args[0]]+'.'
    elif op=='chart':
        for a,n in zip(args[::2],args[1::2]):
            do(v,'bar',label=literal(v,a),amount=number(n))
        assert dict(v.scene.bars)==dict(zip(args[::2],args[1::2]))
    elif op in ('undo','redo','clear-chart','export'):
        do(v,op,revision=v.revision)
        if op=='clear-chart':assert not v.scene.bars
        if op=='export':assert v.svg
        if op in ('undo','redo'):
            target,_=(v.before.back if op=='undo' else v.before.forward)[-1]
            assert target.objects==v.scene.objects
    else:raise KeyError(op)


def execute(case):
    ep=Episode('studio-'+case.domain,case.uid,board(case),reader.known)
    try:
        for text,op,*args in case.turns:
            vm=ep.turn(text,lambda v: command(v,op,*args))
            ep.rows[-1].update(split=case.split,input=single(vm.messages))
    except Refused as err:
        return op+': '+str(err)
    except Exception:
        print('Case failed:',case,flush=True)
        raise
    return ep.rows


def exclusions():
    blocked=set()
    for file in (HERE.parent/'diagram_dialogue/wording-test.csv',HERE/'gesture-language.csv'):
        for r in csv.DictReader(file.open()):
            blocked.update(normalized(r[k]) for k in ('text','reply') if r.get(k))
    for table in ('test','webmeet'):
        for r in records('toolVSS/diagram-dialogue-v1/'+table):
            blocked.update(normalized(r[k]) for k in ('text','reply') if r.get(k))
    from order_check import probes
    blocked.update(normalized(t) for _,_,_,t in probes())
    return blocked


def regenerate():
    global reader
    if not V2:raise RuntimeError('set WIREVM_EDITOR_VERSION=2')
    reader=Readings('rvss')
    base=json.loads((HERE/'dataset.json').read_text())
    splits={}
    blocked=exclusions()
    for domain,stamp in base['manifests'].items():
        path='assistant/editor-v1/'+domain
        assert digest((Path('dataset')/path/'manifest.csv').read_text())==stamp
        for row in records(path):
            assert splits.setdefault(normalized(row['text']),row['split'])==row['split']
    counts=Counter(base['counts'])
    groups=[]
    skipped=defaultdict(Counter)
    coverage=defaultdict(Counter)
    modules=defaultdict(list)
    proposals=list(examples())
    assert not {t for case in proposals for t,*_ in case.turns if t not in reader.known}
    print('candidate episodes',len(proposals),flush=True)
    with get_context('fork').Pool(12) as pool:
        for case,rows in zip(proposals,pool.imap(execute,proposals,chunksize=128),strict=True):
            if isinstance(rows,str):
                skipped[case.domain][rows]+=1
                continue
            keys=[normalized(t) for t,*_ in case.turns]
            if any(not k or k in blocked or splits.get(k,case.split)!=case.split for k in keys):
                skipped[case.domain]['reserved or cross-partition wording']+=1
                continue
            for k in keys:splits[k]=case.split
            groups.append(rows)
            counts[case.split+'.sessions']+=1
            counts[case.split+'.turns']+=len(rows)
            for r,(_,op,*args) in zip(rows,case.turns,strict=True):
                label=op
                if op in ('new','shape','all','layout'):label+='.'+(args[-1] if op in ('new','shape') else args[0])
                coverage[r['split']][label]+=1
                modules[r['source']].append([r[k] for k in [*HEADER,'input']])
    report=dict(counts=counts,distinct=Counter(splits.values()),reader=reader.cache_key,skipped_sessions=skipped,
        by_source={**base['by_source'],**{d:Counter(r[0] for r in rows) for d,rows in modules.items()}},
        new_coverage=coverage,base=dict(space='assistant/editor-v1',domains=list(base['manifests']),
        sha256=digest((HERE/'dataset.json').read_text())))
    print(counts,report['by_source'],skipped,flush=True)
    (WORK/'proposal.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    if os.environ.get('PREVIEW'):return
    report['new_replayed']=validate(groups)
    report['replayed']=Counter(base['replayed'])+report['new_replayed']
    report['manifests']=dict(base['manifests'])
    for d,rows in sorted(modules.items()):
        report['manifests'][d]=publish(SPACE+'/'+d,[*HEADER,'input'],rows)
    report['public']=publish(SPACE+'/public',['wire'],[[str(w)] for w in PUBLIC])
    SPEC.parent.mkdir(parents=True,exist_ok=True)
    SPEC.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('published',digest(SPEC.read_text()),flush=True)


if __name__=='__main__':regenerate()
