"""Expose names, argument provenance and SOP roles. No access to colour assignments or private goals."""
from functools import lru_cache
from .drawing_scene import CAT
from .dialogue_space import pieces
from .destinations import terms
from .terminal_choice import Alternative, Decision

@lru_cache(16384)
def read(sop):
    return terms(sop)


def context(frame,options):
    labels={o.id:o.label.casefold() for o in frame.scene.objects if o.label}
    known=set(labels.values())
    proposed={c.args['name'].casefold() for c in options if c.op=='node'}
    observed=frame.found or ()
    syntax=[]
    tokens=[]
    abstract=[]
    question=frame.question
    positions={}
    by_value={}
    cues=set()
    def translate(t):
        if t in known:
            return '$known'
        if t in proposed:
            return '$new'
        if t in CAT['colour']:
            return '$colour'
        return t
    for turn,(text,sop) in enumerate(frame.messages):
        literals,roles=read(sop or '')
        syntax.extend((str(turn)+k,translate(v)) for k,v in roles)
        vocabulary=set(literals)
        for word in pieces(text):
            if word not in vocabulary:
                continue
            delex=translate(word)
            if delex.startswith('$'):
                by_value.setdefault(word,(len(tokens),turn))
                positions.setdefault(delex,[]).append(len(tokens))
            cues.add('term'+str(turn)+'='+delex)
            tokens.append(word)
            abstract.append(delex)
    total=''.join(str(len(positions.get(k,()))) for k in ('$'+kind for kind in dict(known=0,colour=0,new=0)))
    seen=set(tokens)
    lookup='pending' if frame.found is None else str(len(observed))
    previous=frame.history[-1][1].partition('(')[0] if frame.history else ''
    cues.update((f'count={total}',f'find={lookup}',f'asked={question}',f'prev={previous}',
                 f'state={lookup}/{question}/{total}',f'info={lookup}/{question}',
                 f'first={abstract[:1]}',f'order={tuple(x for x in abstract if x.startswith("$"))}'))
    for k,locs in positions.items():
        for i in locs:
            cues.add('before'+k+'='+(abstract[i-1] if i else '^'))
    for k,v in syntax:
        if v.startswith('$'):
            cues.add('role='+k+v)
    choices=[]
    for c in options:
        args=c.args
        action=c.op
        description=CAT['operation'][action]
        prop=args.get('property')
        if prop:
            action+='.'+prop
            description+=' '+CAT['property'][prop]
            if prop=='size':
                action+='.'+args['value']
        if c.op=='ask':
            action+='.'+args['problem']
            description+=' '+CAT['question'][args['problem']]
        vocabulary=set(pieces(description))
        prior=len(seen & vocabulary)/max(1,len(vocabulary))**.5
        # Optional object evidence is defined for every operation with references.
        attrs=[]
        order=[]
        for role,value in c.values:
            for ref in value if isinstance(value,tuple) else (value,):
                if ref not in labels and not any(o.id==ref for o in frame.scene.objects):
                    continue
                loc=by_value.get(labels.get(ref))
                origin='unseen'
                if loc:
                    origin='reply' if loc[1] else 'named'
                elif ref in observed and positions.get('$colour'):
                    loc=(positions['$colour'][0],0)
                    origin='found'
                attrs.extend((role+'='+origin,role+'='+question+'/'+origin,
                              role+'='+lookup+'/'+origin,role+'='+str(ref in observed)))
                if loc:
                    i=loc[0]
                    order.append(i)
                    prior+=.5
                    attrs.append(role+'<'+(abstract[i-1] if i else '^'))
                    attrs.append(role+'>'+str(abstract[i+1:i+2]))
                elif frame.scene.get(ref).kind=='node':
                    prior-=.5
        if len(order)>1:
            ascending=order==sorted(order)
            prior+=.25 if ascending else -.25
            attrs.extend((f'forward={ascending}',f'forward={ascending}/{question}'))
        choices.append(Alternative(action,tuple(attrs),prior))
    return Decision(tuple(sorted(cues)),tuple(syntax),tuple(choices))


class Policy:
    def __init__(self,model):
        self.model=model

    def __call__(self,frame,options):
        scores=self.model.scores(context(frame,options))
        return options[max(range(len(scores)),key=scores.__getitem__)]
