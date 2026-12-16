"""One measured comparison. Each intervention reruns the entire session with a single help source."""
from collections import Counter,defaultdict
from functools import partial
import hashlib,json,csv
import numpy as np

from scenarios import HERE,frozen
from wording_test import test,DEST,STYLE
from wording_fit import BASE,EXPANDED
from course import run,expected,same,released,prerequisite
from wirevm.tools.drawing_policy import Policy,context,lexical
from wirevm.tools.terminal_choice import Model
from wirevm.vm import Refused

ACTIONS=dict(add='node',group='group',rename='rename',colour='set',large='set',label='set',
             redirect='redirect',arrow='arrow',stop='stop')
HELP=('operation','arguments','reference','clarification')
EXPECTED='c98ae3dbab182547914d2fabb0198ad20cf8b6f6aa2ef12813719d97e9c6994f'


def repair(component,policy,t,i,frame,menu,choice):
    step=t.turns[i]
    def best(choices):
        if not choices:
            return choice
        scores=policy.model.scores(context(frame,menu))
        return max(choices,key=lambda x:scores[menu.index(x)])
    if component=='clarification':
        if not prerequisite(step,frame):
            offered=[c for c in menu if c.op=='ask' and released(step,frame,c)]
            if offered:
                return best(offered)
        if choice.op=='ask':
            return best([c for c in menu if c.op!='ask'])
        return choice
    if component=='reference' and step.get('selector') and frame.found is None:
        return best([c for c in menu if c.op=='find' and c.args['query']==step['selector']])
    if choice.op in ('ask','find'):
        return choice
    op=ACTIONS[step['change'][0]]
    if component=='operation':
        # Same public choices, including all property types for the set operation.
        return best([c for c in menu if c.op==op])
    if choice.op!=op or op=='stop':
        return choice
    goal=expected(t,i+1)
    valid=[]
    for c in menu:
        if c.op!=op:
            continue
        try:
            if same(frame.scene.edit(c.op,c.args)[0],goal):
                valid.append(c)
        except Refused:
            pass
    if component=='arguments':
        return best(valid)
    if op=='arrow' and valid:
        return best([c for c in menu if c.op==op and any(
            set(c.args.values())==set(v.args.values()) for v in valid)])
    return choice


def measure(rows,tasks):
    parts=Counter()
    pairs=defaultdict(list)
    confusion=Counter()
    first=Counter()
    nochange=defaultdict(Counter)
    invalid=0
    for r,t in zip(rows,tasks,strict=True):
        assert r['uid']==t.uid
        parts[t.style]+=r['success']
        if not r['success']:
            first[r['first']]+=1
        if t.style=='pair':
            pairs[t.family].append(r['success'])
        finals=[q for q in r['turns'] if q['turn']==2]
        if t.style=='quiet':
            d=nochange['comment' if int(t.uid.split('-')[1])<16 else 'unsupported']
            d['total']+=1
            d['whole']+=r['success']
            d['reached']+=int(bool(finals))
            d['attempted']+=int(any(q['op'] not in ('stop','ask','find') for q in finals))
            d['edited']+=int(any(q['status']=='valid' for q in finals))
        for q in r['turns']:
            invalid+=q['status']=='invalid'
            if q['op'] not in ('ask','find'):
                goal=t.turns[q['turn']]['change'][0]
                used=q['op']
                if used=='set':
                    used+='.'+q['arguments']['property']
                confusion[(goal,used)]+=1
    assert len(pairs)==16 and all(len(group)==2 for group in pairs.values())
    return (dict(completed=sum(parts.values()),total=len(tasks),part=dict(parts),
                both=sum(all(group) for group in pairs.values()),no_change=dict(nochange),
                first=dict(first),visual_rejections=invalid),confusion)


def delta(a,b):
    blocks=defaultdict(list)
    for l,r in zip(a,b,strict=True):
        assert l['uid']==r['uid']
        blocks[l['family']].append(l['success']-r['success'])
    nums=np.array([sum(v) for v in blocks.values()])
    denom=np.array([len(v) for v in blocks.values()])
    idx=np.random.default_rng(731).integers(0,len(nums),size=(10000,len(nums)))
    q=nums[idx].sum(1)/denom[idx].sum(1)
    return [round(float(100*z),2) for z in [nums.sum()/denom.sum(),*np.quantile(q,[.025,.975])]]


def evaluate():
    assert hashlib.sha256((HERE/STYLE).read_bytes()).hexdigest()==EXPECTED
    tasks=test()
    inputs=json.loads((DEST/'inputs.json').read_text())
    runs={'simple':[run(t,inputs,lexical) for t in tasks],
          'qwen':json.loads((DEST/'reference.json').read_text())}
    comparison={}
    models={}
    counts={}
    controls={}
    old,original=frozen('test')
    for name,file in [('roles',BASE),('expanded',EXPANDED)]:
        model=Model.load(file)
        models[name]=dict(parameters=len(model.weights)+len(model.dense),bytes=file.stat().st_size,
                          sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        actor=Policy(model)
        runs[name]=[run(t,inputs,actor) for t in tasks]
        rows=[run(t,original,actor) for t in old]
        controls[name]=sum(r['success'] for r in rows)
        comparison[name]={}
        for kind in HELP:
            assisted=[run(t,inputs,actor,intervention=partial(repair,kind,actor)) for t in tasks]
            comparison[name][kind]=sum(r['success'] for r in assisted)
            (DEST/(name+'-'+kind+'.json')).write_text(json.dumps(assisted))
    matrix=[]
    for name,rows in runs.items():
        metric,confusion=measure(rows,tasks)
        counts[name]=metric
        matrix.extend([name,k,v,n] for (k,v),n in sorted(confusion.items()))
        print(name,metric,flush=True)
    with (HERE/'operation-confusions.csv').open('w') as f:
        csv.writer(f,lineterminator='\n').writerows([['policy','requested','chosen','count'],*matrix])
    result=dict(scores=counts,interventions=comparison,original_control=controls,models=models,
                delta_pp=delta(runs['expanded'],runs['roles']))
    print('interventions',comparison,'control',controls,'delta',result['delta_pp'])
    (DEST/'wording-runs.json').write_text(json.dumps(runs))
    (HERE/'wording-results.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    evaluate()
