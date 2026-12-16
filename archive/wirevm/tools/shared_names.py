"""Alternative user surfaces with source offsets, independent of the chosen service."""
from collections import Counter
from dataclasses import dataclass
import csv
import io

from .dialogue_space import WORDS
from .discourse import surface
from .destinations import terms
from .entry_lexicon import segments


@dataclass(frozen=True)
class Edit:
    step: int
    start: int
    end: int
    phrase: tuple
    value: str


class SharedNames:
    def __init__(self,table):
        self.table = dict(table)

    @classmethod
    def load(cls,blob):
        rows = list(csv.DictReader(io.StringIO(blob.decode())))
        table = {surface(r['expression']):r['meaning'] for r in rows}
        if len(table)!=len(rows) or not all(k and v for k,v in table.items()):
            raise ValueError('ambiguous or empty interpretation')
        return cls(table)

    def edits(self,text,sop,step):
        if not sop or step%2:
            return ()
        matches = list(WORDS.finditer(text))
        words = surface(text)
        literals = Counter(terms(sop)[0])
        found = []
        for i,j,p in segments(text,sop):
            if p not in self.table or not Counter(p)<=literals:
                continue
            value = self.table[p]
            replacement = surface(value)
            if any(words[max(0,i-n):i]==replacement[:n] or words[j:j+n]==replacement[-n:]
                   for n in range(1,len(replacement)+1)):
                continue
            lo,hi = matches[i].start(),matches[j-1].end()
            if surface(text[lo:hi])!=p:
                raise ValueError('source mismatch')
            found.append(Edit(step,lo,hi,p,value))
        chosen = []
        for a in sorted(found,key=lambda a:(a.start-a.end,a.start)):
            def crosses(b):
                return b.start<a.end and b.end>a.start
            if any(crosses(b) and b.value!=a.value for b in found) or any(map(crosses,chosen)):
                continue
            chosen.append(a)
        return tuple(sorted(chosen,key=lambda a:a.start))

    @staticmethod
    def apply(text,edits):
        end = len(text)
        for e in reversed(edits):
            if not 0<=e.start<e.end<=end or surface(text[e.start:e.end])!=e.phrase:
                raise ValueError('wrong source or overlapping edits')
            text = text[:e.start]+e.value+text[e.end:]
            end = e.start
        return text

    def episode(self,prefix):
        if not prefix or len(prefix)%2==0 or any(call for _,_,call in prefix[::2]):
            raise ValueError('expected observations through the current user message')
        start = max((i+1 for i,(_,_,call) in enumerate(prefix) if call),default=0)
        return tuple(e for i in range(start,len(prefix),2) for e in self.edits(*prefix[i][:2],i))

    def alternate(self,prefix,edits,read):
        view = list(prefix)
        for i in sorted({e.step for e in edits}):
            text,sop,obs = prefix[i]
            if i%2 or obs or not sop:
                raise ValueError('only interpreted user statements may be recoded')
            other = self.apply(text,[e for e in edits if e.step==i])
            syntax = read(other)
            if syntax:
                view[i] = (other,syntax,None)
        return view


def resolve_after(decision,edits,fields,prefix):
    """Only the actual selected source can license a late interpretation."""
    c = decision.projection.contract
    args = decision.values.copy()
    for k,a in decision.projection.selected.items():
        if any(link.act in ('@call','@result') for link in a.typed):
            continue
        quoted = {(step,lo,hi) for _,step,lo,hi in a.quotes}
        for link in a.typed:
            if link.act=='@user' and link.span:
                offsets = list(WORDS.finditer(prefix[link.step][0]))
                i,j = link.span
                quoted.add((link.step,offsets[i].start(),offsets[j-1].end()))
        matches = {e.value for e in edits if surface(a.value)==e.phrase and
                   (e.step,e.start,e.end) in quoted}
        if len(matches)==1:
            v = matches.pop()
            spec = fields[c.service][k]
            if not spec['is_categorical'] or v in spec['possible_values']:
                args[k] = v
    return args


def interpretations(policy,scorer,names,prefix,read):
    """Return the unmodified, late and early decisions on the same observed prefix."""
    from .joint_transition import transitions
    base = transitions(policy,prefix)
    chosen = scorer.pick(base)
    original = base.action(chosen)
    edits = names.episode(prefix)
    late = original
    if edits and original is not None:
        fields = policy.base.policy.dialogue.sources.fields
        args = resolve_after(base.decisions[chosen-2],edits,fields,prefix)
        late = (original[0],args)
    view = names.alternate(prefix,edits,read)
    alt = base if view==prefix else transitions(policy,prefix,binding_view=view)
    early = chosen if alt is base else scorer.pick(alt)
    return base,alt,(chosen,chosen,early),(original,late,alt.action(early)),edits
