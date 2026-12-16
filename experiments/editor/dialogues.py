"""Reconstruct sessions from the prior task archives. Match the independently specified scene after each edit."""
from itertools import groupby
from traces import *
from course import expected,InvalidGoal
from scenarios import Task

def archive(part):
    folder='toolVSS/diagram-'+('wording' if part=='varied' else 'dialogue')+'-v1/'
    readings={r['text']:r['sop'].replace('\\n','\n') for r in records(folder+('client-syntax' if part=='varied' else 'syntax'))}
    tasks=records(folder+('extra-goals' if part=='varied' else 'training'))
    for uid,rows in groupby(tasks,key=lambda r:r['uid']):
        steps=list(rows)
        first=steps[0]
        nodes=[x.split('=') for x in first['nodes'].split('|')]
        def make():
            t=Task(uid,first['family'],first['style'],nodes,[dict(change=r['change'].split('|')) for r in steps])
            ep=Episode(part,uid,Canvas.initial(nodes),readings)
            for i,r in enumerate(steps):
                op,*a=t.turns[i]['change']
                try:
                    goal=expected(t,i+1)
                except (InvalidGoal,KeyError):
                    raise Refused('archive goal')
                shade=r.get('lookup',r.get('selector',''))
                q=r['question']
                def start(vm):
                    if shade:
                        do(vm,'find',query=literal(vm,shade))
                        if not vm.matches:
                            raise Refused('no matching colour')
                    if q:
                        if q=='which':
                            named=[obj(vm,k) for k in a if obj(vm,k) not in vm.matches]
                            if len(named)!=1 or len(vm.matches)<2:
                                raise Refused('ambiguous question')
                            anchor,=named
                            literal(vm,vm.scene.get(anchor).label)
                        else:
                            if len(vm.matches)!=1:
                                raise Refused('ambiguous colour')
                            anchor,=vm.matches
                        do(vm,'ask-link',problem='issue.'+q,anchor=anchor)
                    elif op=='arrow':
                        ids=[obj(vm,x) for x in a]
                        for k in ids:
                            if k not in vm.matches:
                                literal(vm,vm.scene.get(k).label)
                        if shade and (len(vm.matches)!=1 or vm.matches[0] not in ids):
                            raise Refused('ambiguous colour')
                        link(vm,*ids)
                    elif op=='stop':
                        do(vm,'cancel',source='user')
                    elif op=='add':
                        do(vm,'node',name=literal(vm,a[0]))
                    elif op=='group':
                        for name in a[:2]:
                            literal(vm,name)
                        group(vm,obj(vm,a[0]),obj(vm,a[1]),a[2])
                    elif op=='redirect':
                        literal(vm,a[0])
                        edge,=[o.id for o in vm.scene.objects if o.kind=='edge']
                        do(vm,'redirect',edge=edge,to=obj(vm,a[0]))
                    elif op=='label':
                        edge,=[o.id for o in vm.scene.objects if o.kind=='edge']
                        paint(vm,edge,'label',a[0])
                    else:
                        literal(vm,a[0])
                        ref=obj(vm,a[0])
                        if op=='large':
                            do(vm,'scale',target=ref,direction='p.grow')
                        elif op=='rename':
                            do(vm,'rename',target=ref,name=literal(vm,a[1]))
                        elif op=='colour':
                            paint(vm,ref,'colour',a[1])
                        else:
                            raise ValueError(op)
                ep.turn(r['text'],start)
                if q:
                    def resolve(vm):
                        _,anchor,ids=vm.pending
                        source,target=[obj(vm,name) for name in a]
                        other=target if source==anchor else source
                        literal(vm,vm.scene.get(other).label)
                        if anchor not in (source,target) or q=='which' and other not in ids:
                            raise Refused('missing anchor')
                        link(vm,source,target)
                    ep.turn(r['reply'],resolve)
                actual={o.id:{k:getattr(o,k) for k in goal[o.id]} for o in ep.session.scene.objects}
                if actual!=goal:
                    raise Refused('independent goal mismatch')
            return ep
        yield uid,make

if __name__=='__main__':
    for part in ('original','varied'):
        output(part,archive(part))
