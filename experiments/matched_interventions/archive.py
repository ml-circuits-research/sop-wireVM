"""Private simulator log. No user annotations enter this projection."""
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import os

from prefixes import files,sha
from wirevm.tools.discourse import contracts
from wirevm.tools.intervention import Act,Kind,unique_contract

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['MDATA'])
PLAN = sha((HERE/'protocol.md').read_bytes())
MAX_FIELDS = 3


@dataclass(frozen=True)
class Step:
    kind: Kind
    action: object
    examples: bool = False


def observed(turn,catalog):
    if turn['speaker']!='SYSTEM':
        raise ValueError('system records only')
    calls = [(f['service'],f['service_call']) for f in turn['frames'] if f.get('service_call')]
    if calls:
        (s,op), = calls
        c, = [c for c in catalog if c.name==(s,op['method'])]
        try:
            act = Act.propose(c,op['parameters'])
        except ValueError:
            act = None
        return Step(Kind.OPERATION,act)
    actions = [(f['service'],a) for f in turn['frames'] for a in f['actions']]
    if not actions or len({s for s,_ in actions})!=1:
        return Step(Kind.STOP,None)
    service = actions[0][0]
    if all(a['act']=='REQUEST' for _,a in actions):
        fields = {a['slot'] for _,a in actions}
        examples = any(a['values'] or a.get('canonical_values') for _,a in actions)
        return Step(Kind.REQUEST,Act.ask(service,fields) if len(fields)==len(actions) else None,examples)
    if all(a['act']=='CONFIRM' for _,a in actions):
        values = {a['slot']:a['canonical_values'][0] for _,a in actions if len(a.get('canonical_values',[]))==1}
        c = unique_contract(catalog,service,values)
        act = Act.propose(c,values,True) if c and len(values)==len(actions) else None
        return Step(Kind.CONFIRM,act)
    return Step(Kind.STOP,None)


def episodes(split,schema):
    catalog = contracts(schema)
    out = {}
    for _,name,group in files((split,)):
        if name=='schema.json':
            continue
        for row in group:
            events = []
            for turn in row['turns'][1::2]:
                step = observed(turn,catalog)
                events.append(step)
                if step.kind==Kind.OPERATION:
                    break
            assert events[-1].kind==Kind.OPERATION
            out[row['dialogue_id']] = events
    return out


def match(choices,step):
    """Zero is a stop target for unavailable transitions, never an exact match."""
    if step.examples or step.action is None:
        return 0
    return choices.index(step.action) if step.action in choices else 0
