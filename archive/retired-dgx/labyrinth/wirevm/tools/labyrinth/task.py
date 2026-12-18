"""Optional two-row task supplied by the host. Only a real next turn resolves an ask."""
from dataclasses import dataclass, replace
from .grounded import World, State, _start, _call, _apply, begin, menu, answer, replay
from .state import norm, WORD
from ...sop import parse, serialize


@dataclass(frozen=True)
class Task:
    world: World
    names: tuple
    choose: object
    state: State
    trace: str
    sources: tuple = ()
    n: int = 0
    waiting: bool = False

    @classmethod
    def create(cls, fields, goals, options, navigator):
        """The application has already displayed the two named options and bound the request."""
        labels = tuple(norm(x) for x in options)
        if (len(labels)!=2 or len(set(labels))!=2 or 'no' in labels
                or not all(WORD.fullmatch(x) for x in labels)):
            raise ValueError('need two different single-word option names')
        w = World(tuple(fields),tuple(goals),None)
        for f in w.fields:
            for snapshot in (f.rows, f.revision):
                if snapshot and any(not WORD.fullmatch(x) for row in snapshot for x in row):
                    raise ValueError('task pilot only renders single-word values')
        s = begin(w)
        return cls(w,labels,navigator,s,serialize(_start(s)))

    def advance(self,turn,limit):
        """Return proposed changes only. The adapter commits after reader success."""
        trace, sources, state, n = parse(self.trace), dict(self.sources), self.state, self.n
        world, calls = self.world, []
        def response(status, texts, tag, proposed, evidence=()):
            return (dict(status=status, sentences=texts, calls=calls, evidence=list(evidence),
                         explanation=dict(task=tag, options=self.names, sop=serialize(trace),
                                          active=state.active, steps=n)), proposed)
        if self.waiting:
            if len(turn.words)!=1 or turn.words[0] not in (*self.names,'no'):
                return response('abstained',[],'unresolved-choice',self)
            token = turn.words[0]
            world = replace(world,choice=None if token=='no' else self.names.index(token))
            state, result, _ = _apply(world,state,trace[-1],n,sources)
            trace.append(result)
            n += 1
        for _ in range(limit):
            move = self.choose(state)
            if move not in menu(state):
                raise ValueError('illegal learned action')
            call = _call(state,move,n,sources)
            calls.append(str(call))
            trace.append(call)
            if move[0]=='ask':
                pending = replace(self,world=world,state=state,n=n,sources=tuple(sources.items()),
                                  trace=serialize(trace),waiting=True)
                return response('complete',['Which one?'],'await-choice',pending)
            state, result, _ = _apply(world,state,call,n,sources)
            trace.append(result)
            n += 1
            if state.stop:
                if replay(world,serialize(trace))!=state:
                    raise RuntimeError('task replay failed')
                if state.stop=='abstain':
                    if not state.blocked:
                        return response('abstained',[],'unsupported-stop',self)
                    return response('complete',["I don't know."],'verified-blocker',None)
                values = answer(state)
                evidence = [dict(field=field,**values[field]) for field in world.goals]
                return response('complete',[r['value']+'.' for r in evidence],
                                'verified-answer',None,evidence)
        return response('abstained',[],'budget',self)
