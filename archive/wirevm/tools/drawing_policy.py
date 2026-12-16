"""Role bindings for toolVSS. All linguistic evidence comes from the reader's circuits."""
from collections import defaultdict
from functools import lru_cache

from ..sop import parse
from .drawing_scene import CAT
from .dialogue_space import pieces
from .terminal_choice import Alternative,Decision


@lru_cache(32768)
def graph(sop):
    """For each literal retain its own role, governing verb and referential path.
    The order of wires, surface offsets, capitalization and neighboring tokens are irrelevant.
    """
    wires=parse(sop or '')
    objects={w.id:w for w in wires}
    outgoing=defaultdict(list)
    direct=defaultdict(set)
    for w in wires:
        for key,ref in w.refs():
            outgoing[w.id].append((key,ref))
        # Relations are themselves wires with references to their two endpoints.
        for a in w.all('from'):
            for b in w.all('to'):
                if a in objects and b in objects:
                    outgoing[a].append((w.type+'/'+str(w.get('marker','')).casefold(),b))
    for root in wires:
        for v in root.all('verb'):
            todo=[(root.id,'',frozenset())]
            while todo:
                key,path,visited=todo.pop()
                if key in visited:
                    continue
                direct[key].add((v.casefold(),path))
                for role,dest in outgoing[key]:
                    todo.append((dest,path+'/'+role,visited|{key}))
    result=[]
    for w in wires:
        for k,value in w.strings():
            result.append((value.casefold(),w.type+'/'+k,tuple(sorted(direct[w.id]))))
    return tuple(sorted(result))


def action_name(c):
    a=c.op
    if c.op=='ask':
        return a+'.'+c.args['problem']
    if c.op=='set':
        a+='.'+c.args['property']
        if c.args['property']=='size':
            a+='.'+c.args['value']
    return a


def context(frame,options):
    labels={o.id:o.label.casefold() for o in frame.scene.objects}
    kinds={o.id:o.kind for o in frame.scene.objects}
    known=set(labels.values())
    observed=frame.found or ()
    lookup='pending' if frame.found is None else str(len(observed))
    question=frame.question
    cues={f'lookup={lookup}',f'question={question}',f'information={lookup}/{question}'}
    syntax=[]
    evidence=defaultdict(set)
    queries=set()
    for turn,(_,sop) in enumerate(frame.messages):
        for value,key,paths in graph(sop):
            abstract=value
            if value in known:
                abstract='$object'
            elif value in CAT['colour']:
                abstract='$colour'
                queries.add(value)
            base=str(turn)+'/'+key
            syntax.append((base,abstract))
            cues.add(base+'='+abstract)
            cues.add('word='+abstract)
            e=evidence[value]
            e.add(base)
            e.add(base+'='+abstract)
            for verb,path in paths:
                relation=base+'@'+path
                cues.update((relation+'='+abstract,relation+'~'+verb,verb+'='+abstract))
                syntax.append((relation,verb))
                e.update((relation,relation+'~'+verb))
    def argument(role,ref):
        # Bind a handle to the name or lookup observation that introduced it.
        if ref in labels:
            value=labels[ref]
            yield role+'#'+kinds[ref]
            yield role+'#observed='+str(ref in observed)
            if ref in observed:
                for key in queries:
                    for location in evidence[key]:
                        yield role+'#lookup/'+location
        else:
            value=str(ref).casefold()
        for location in evidence.get(value,()):
            yield role+'@'+location
        yield role+'#source='+str(value in evidence)+'/'+question+'/'+str(ref in observed)
    choices=[]
    for c in options:
        attrs=set()
        for role,v in c.values:
            for ref in v if isinstance(v,tuple) else (v,):
                attrs.update(argument(role,ref))
        choices.append(Alternative(action_name(c),tuple(sorted(attrs)),0.))
    return Decision(tuple(sorted(cues)),tuple(sorted(syntax)),tuple(choices))


def lexical(frame,options):
    """Separate untrained reference. Set overlap only. No weighted prior in either fitted policy."""
    supplied={word for _,s in frame.messages for word,_,_ in graph(s)}
    names={o.id:o.label.casefold() for o in frame.scene.objects}
    def score(c):
        terms=set(pieces(CAT['operation'][c.op]))
        for key,x in c.values:
            for v in x if isinstance(x,tuple) else (x,):
                terms.add(names.get(v,v).casefold())
        return len(supplied & terms)
    return max(options,key=score)


class Policy:
    def __init__(self,model):
        self.model=model

    def __call__(self,frame,options):
        scores=self.model.scores(context(frame,options))
        return options[max(range(len(scores)),key=scores.__getitem__)]
