"""Counterfactual word order on constant scenes and a paired audit of saved free runs."""
import json, sys
from itertools import permutations
from play import *
from distribute import quantize
from wirevm.tools.editor_policy import graph

def probes():
    # Independent of the old templates' vocabularies. All orders per board.
    rng=random.Random(158)
    names='Delta Pine Harbor Juniper Cedar Falcon Meadow Bay Iris Orion Neptune Summit Valley Redwood Oak Rocket'.split()
    for i in range(60):
        pool=rng.sample(names,5)
        objects=pool[:3]
        rng.shuffle(pool)
        scene=Canvas.initial([(v,'blue') for v in pool])
        for x,y,z in permutations(objects):
            text=f'Arrange {x}, {y} and {z} in a column.'
            yield i,scene,(x,y,z),text

def evaluate(folder,legacy=False):
    rows=list(probes())
    reader=Readings('rvss')
    texts=[r[-1] for r in rows]
    circuits=reader.read(texts,jobs=2,chunk=190)
    assert not set(map(normalized,texts)).intersection(
        normalized(r['text']) for ep in episodes(('train','dev','test')) for r in ep)
    report=dict(texts=len(rows),boards=len(rows)//6,read=sum(bool(c) for c in circuits))
    good=[]
    distinct=0
    for (i,board,names,text),sop in zip(rows,circuits):
        if not sop:continue
        e={word:(k,links) for word,k,links in graph(sop,ordered=not legacy)}
        keys={e.get(name.casefold()) for name in names}
        distinct+=len(keys)==3 and None not in keys
        good.append((i,Request(Session.start(board),text,sop),names))
    report['distinct_roles']=distinct
    for m in ('toolVSS','wireVSS'):
        correction_path=folder/(m+'-order.json')
        correction=json.loads(correction_path.read_text())['weights'] if correction_path.exists() else {} if legacy else None
        model=Wires(m,weights=quantize(m)[1],correction=correction)
        matched=Counter()
        errors=Counter()
        for offset in range(0,len(good),64):
            batch=good[offset:offset+64]
            for (b,x,seq),result in zip(batch,model.run([r[1] for r in batch]),strict=True):
                before=x.session.scene
                after=result.session.scene
                base=next(o for o in before.nodes() if o.label==seq[0])
                positions={label:(base.x,base.y+320*j) for j,label in enumerate(seq)}
                # The first node stays in place. Unmentioned nodes and properties stay unchanged.
                expected=tuple(replace(o,x=positions[o.label][0],y=positions[o.label][1])
                               if o.label in positions else o for o in before.objects)
                if not result.error and expected==after.objects and not after.bars and not result.session.pending:
                    matched[b]+=1
                else:errors[result.error or 'wrong effect']+=1
        report[m]=dict(solved=sum(matched.values()),every_order=sum(v==6 for v in matched.values()),errors=errors)
    return report

def runs(folder):
    summary={}
    for model in ('wireVSS','toolVSS'):
        scores={}
        for split in ('dev','test'):
            rows=json.loads((folder/(model+'-'+split+'.json')).read_text())
            correct=lambda rs:sum(r['metrics']['success'] for r in rs)
            layouts=[r for r in rows if 'tool.draw-layout ' in r['target']]
            scores[split]=dict(total=len(rows),solved=correct(rows),layouts=len(layouts),
                layouts_solved=correct(layouts),layout_errors=Counter(
                    r['error'] or 'wrong effect' for r in layouts if not r['metrics']['success']),
                mistakes_by_kind={})
            for metric in ('multiple','board','speech','unwanted','refusal'):
                vals=[r['metrics'][metric] for r in rows if metric in r['metrics']]
                scores[split]['mistakes_by_kind'][metric]=[sum(vals) if metric in ('unwanted','refusal') else len(vals)-sum(vals),len(vals)]
        scores['wording']=json.loads((folder/(model+'-test-report.json')).read_text())['wording']
        summary[model]=scores
    return summary

if __name__=='__main__':
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else WORK
    if '--current' in sys.argv:
        import wirevm.tools.editor_policy as policy
        policy.SHAPE_FEATURES=frozenset(policy.BOOK['shape'])
    if '--measure' in sys.argv:
        import compare
        compare.WORK=folder
        for m in ('wireVSS','toolVSS'):
            path=folder/(m+'-order.json')
            correction=json.loads(path.read_text())['weights'] if path.exists() else {}
            model=Wires(m,os.environ.get('DEVICE','cpu'),correction=correction)
            for split in ('dev','test'):
                compare.evaluate(m,model,split,96)
    report=dict(saved=runs(folder),permutations_int8=evaluate(folder,'--legacy' in sys.argv))
    print(json.dumps(report,indent=2))
    (folder/'order-check.json').write_text(json.dumps(report,indent=2)+'\n')
