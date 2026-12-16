"""One unresolved coordinate of an existing operation. No I/O or execution rights."""
from dataclasses import dataclass
from hashlib import sha256
import json
from secrets import token_hex

from .discourse import parse, surface


@dataclass(frozen=True)
class Gap:
    method: tuple
    assigned: tuple
    role: str


def gap(decision):
    if decision is None:
        return None
    c = decision.projection.contract
    if c is None:
        return None
    assigned = decision.values
    missing = set(c.required)-assigned.keys()
    if len(missing)!=1 or not assigned.keys()<=set(c.required+c.optional):
        return None
    role, = missing
    return Gap(c.name,tuple(sorted(assigned.items())),role)


@dataclass(frozen=True)
class Option:
    value: str
    source: str
    step: int = -1


def visible(cell,prefix):
    """Require an actual user mention with a source address for this candidate."""
    words = surface(cell.value)
    if not words:
        return None
    for link in reversed(cell.typed):
        if link.act!='@user' or not link.span or not 0<=link.step<len(prefix) or link.step%2:
            continue
        text,sop,_ = prefix[link.step]
        lo,hi = link.span
        if sop and surface(text)[lo:hi]==words:
            return Option(cell.value,'mention',link.step)
    for _,step,lo,hi in cell.quotes:
        if step%2 or not 0<=step<len(prefix):
            continue
        text,sop,_ = prefix[step]
        if not sop or text[lo:hi]!=cell.value:
            continue
        if any(surface(v)==words for w in parse(sop) for _,v in w.strings()):
            return Option(cell.value,'literal',step)


@dataclass(frozen=True)
class Menu:
    service: str
    role: str
    description: str
    options: tuple


class Offers:
    def __init__(self,schema):
        self.fields = {(s['service_name'],f['name']):f for s in schema for f in s['slots']}

    def build(self,prefix,decision):
        goal = gap(decision)
        if goal is None:
            return None
        service = goal.method[0]
        spec = self.fields[service,goal.role]
        public = set(spec['possible_values']) if spec['is_categorical'] else set()
        if public and len(public)<=8:
            options = [Option(v,'public') for v in sorted(public)]
        else:
            options = []
            for cell in decision.projection.grid.get(goal.role,()):
                if cell.value and (not public or cell.value in public):
                    item = visible(cell,prefix)
                    if item:
                        options.append(item)
        if not 1<=len(options)<=8 or len({surface(o.value) for o in options})!=len(options):
            return None
        return Menu(service,goal.role,spec['description'],tuple(sorted(options,key=lambda o:o.value)))


def snapshot(prefix):
    return sha256(json.dumps(prefix,sort_keys=True,ensure_ascii=False).encode()).digest()


class OneChoice:
    """Bound to one dialogue. The host must provide its current observed prefix at reply."""
    def __init__(self,offers):
        self.offers = offers
        self.pending = None
        self.used = False

    def ask(self,prefix,decision):
        if self.used:
            return None
        menu = self.offers.build(prefix,decision)
        if menu is None:
            return None
        key = token_hex(16)
        self.pending = key,snapshot(prefix),gap(decision),menu
        self.used = True
        return key,menu

    def reply(self,prefix,key,choice):
        """A menu choice creates a proposal and never grants permission to run it."""
        if not self.pending or self.pending[0]!=key:
            return None
        _,saved,goal,menu = self.pending
        self.pending = None
        if saved!=snapshot(prefix) or choice not in {o.value for o in menu.options}:
            return None
        return goal.method,dict(goal.assigned)|{goal.role:choice}
