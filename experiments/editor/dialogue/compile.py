"""Build real SOP programs from simulation actions. No sentence matching in the provider."""
if __package__:
    from shared import *
    from .scenarios import KINDS
else:
    from prepare import *
    from scenarios import KINDS
from types import SimpleNamespace
import subprocess


def compile_goal(vm,g):
    def call(op,**args):
        return do(vm,'dialog-'+op,**args)
    k=g.action
    if k=='select':return do(vm,'select',target=obj(vm,g.subject))
    if k=='paint':return paint(vm,vm.focus,'colour',g.value)
    if k in ('undo','redo'):return do(vm,k,revision=vm.revision)
    if k=='arrow':return link(vm,obj(vm,g.subject),obj(vm,g.value))
    if k=='delete':return do(vm,'delete',target=obj(vm,g.subject))
    if k=='fill':
        _,slot=call('pending',source='user')
    else:
        root,*parts=g.subject.split('/')
        person='party.'+root
        if g.via=='resume':
            person,=call('resume',source='user')
        elif g.via:
            person,=call('find',mention=literal(vm,g.via))
        else:
            for role in parts:
                person,=call('relate',parent=person,role=literal(vm,role),kind='kind.'+KINDS[role])
        if k=='owner':
            result,=call('owner',subject=person)
            return call('report',finding=result)
        slot,=call('field',subject=person,field='field.'+g.field)
    if k=='ask':return call('ask',address=slot)
    if k=='read':result,=call('read',address=slot)
    elif k=='test':result,=call('test',address=slot,value=literal(vm,g.value))
    else:return call('write' if k=='fill' else k,address=slot,value=literal(vm,g.value))
    return call('report',finding=result)


class Reference:
    """Separate task representation. It knows no SOP wire ids, VM code or generated programs."""
    def __init__(self,labels):
        self.labels={k:'grey' for k in labels}
        self.arrows=[]
        self.fields={}
        self.names={}
        self.selected=''
        self.waiting=()
        self.paint=None

    def expect(self,g,s,response):
        k=g.action
        pair=g.subject,g.field
        if k=='select':self.selected=g.subject
        elif k=='paint':
            assert self.selected==g.subject
            self.paint=g.subject,g.value
            self.labels[g.subject]=g.value
        elif k in ('undo','redo'):
            target,colour=self.paint
            self.labels[target]='grey' if k=='undo' else colour
        elif k=='arrow':self.arrows.append((g.subject,g.value))
        elif k=='delete':
            del self.labels[g.subject]
        elif k in ('write','correct','fill'):
            if k=='correct':assert pair in self.fields
            if k=='fill':
                assert self.waiting==pair
                self.waiting=()
            self.fields[pair]=g.value.casefold()
            if g.field=='name':self.names[g.subject]=g.value
        elif k=='deny':
            assert self.fields.pop(pair)==g.value.casefold()
        elif k=='ask':
            self.waiting=pair
            assert response.endswith('?')
        elif k=='test':
            assert response==('Yes.' if self.fields[pair]==g.value.casefold() else 'No.')
        elif k in ('owner','read'):
            if g.via and g.via!='resume':
                options=[a for a,v in self.names.items() if v==g.via]
                assert g.subject in options
            else:options=[g.subject]
            if len(options)>1:
                assert response.endswith('?')
            elif k=='owner':
                assert response==('Yours.' if g.subject.startswith('user/') else 'Mine.')
            elif pair in self.fields:
                assert response.casefold()==self.fields[pair]+'.',(g,response,self.fields)
            else:assert response=='I don’t know that yet.'
        else:raise ValueError(g)
        assert self.waiting==((s.world.path(s.world.waiting[0]),s.world.waiting[2]) if s.world.waiting else ())
        actual={(s.world.path(key),field):f.value.casefold() for (key,field),f in s.world.current().items() if f.positive}
        assert self.fields==actual,(g,actual,self.fields)
        assert {o.label:o.colour for o in s.scene.nodes()}==self.labels
        assert [(s.scene.get(o.start).label,s.scene.get(o.end).label) for o in s.scene.objects
                if o.kind=='edge']==self.arrows


def build(scenario):
    split,family,uid,nodes,goals=scenario
    s=Session.start(Canvas.initial([(n,'grey') for n in nodes]))
    ref=Reference(nodes)
    rows=[]
    for i,g in enumerate(goals):
        sop=READINGS[g.text]
        try:
            if not sop:raise Refused('missing reading')
            sop=' || '.join(single(parse(p)) for p in re.split(r'\s+\|\|\s+',sop))
            before=s
            vm=s.begin(sop)
            compile_goal(vm,g)
            row=dict(split=split,source='talk-'+family,session=uid,turn=str(i),text=g.text,syntax=sop,example='base')
            s=store(row,vm)
            ref.expect(g,s,vm.response)
            if g.action not in ('select','paint','arrow','delete','undo','redo'):
                assert (before.scene,before.focus)==(s.scene,s.focus)
            rows.append([row[k] for k in COLUMNS])
        except Refused as exc:
            return None,[split,family,uid,i,g.text,sop,str(exc)]
    return rows,None


def batch(cases):
    return [build(c) for c in cases]


def groups():
    source=list(scenarios(protect()))
    for n in range(0,len(source),48):yield source[n:n+48]


def compile_data():
    global READINGS
    with gzip.open(WORK/'readings.csv.gz','rt') as f:READINGS=dict(csv.reader(f))
    # A failed parse is a reader diagnostic. Keep the request and the session intact.
    missing=[text for text,sop in READINGS.items() if not sop]
    reader=Readings('brainvss')
    original=Readings('rvss').cache_key
    with gzip.open(WORK/'reader-errors.csv.gz','wt') as out:
        report=csv.writer(out,lineterminator='\n')
        report.writerow(['text','reader','reason','alternate','alternate_syntax'])
        for text,sop in zip(missing,reader.read(missing),strict=True):
            report.writerow([text,original,'missing reading',reader.cache_key,sop])
            READINGS[text]=sop
    print('rVSS missing',len(missing),'read by brainVSS',sum(bool(READINGS[t]) for t in missing),flush=True)
    counts=Counter()
    causes=Counter()
    size=Counter()
    with gzip.open(WORK/'new.partial','wt',compresslevel=1) as out,gzip.open(WORK/'failures.csv.gz','wt') as fail,Pool(9) as pool:
        wr=csv.writer(out,lineterminator='\n')
        rejected=csv.writer(fail,lineterminator='\n')
        rejected.writerow(['split','family','session','turn','text','syntax','reason'])
        for j,part in enumerate(pool.imap(batch,groups())):
            for rows,problem in part:
                if problem:
                    rejected.writerow(problem)
                    causes[problem[-1]]+=1
                    continue
                wr.writerows(rows)
                counts[rows[0][0]]+=len(rows)
                size[rows[0][0]]+=1
            if j%100==0:print(j,counts,causes,flush=True)
    (WORK/'new.partial').replace(WORK/'new.csv.gz')
    print(counts,size,causes,flush=True)

if __name__=='__main__':compile_data()
