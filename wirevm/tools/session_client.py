"""Session and observation proxies. Only SOP text/UTF-8 bytes may cross process boundaries as state."""
from dataclasses import dataclass, asdict, field
from functools import cached_property
from . import runtime
from .editor_scene import Figure, Canvas
from .conversation import World
from ..sop import Wire, parse
from ..vm import Refused


def wire(row):
    return Wire(row['id'],row['type'],list(map(tuple,row['slots'])))


def sentences(syntax):
    result=[]
    for sentence in syntax.split(' || '):
        wires=parse(sentence)
        if not wires or len({w.id for w in wires})!=len(wires) or any(not w.type.startswith('syntax.') for w in wires):
            raise Refused('invalid reading')
        result.append([vars(w) for w in wires])
    return result


def perception(syntax,index,*,literal_parts=False):
    data=runtime.request('perception',sentences=sentences(syntax),index=index,parts=literal_parts)
    return map(wire,data)


def canvas(scene):
    objects=tuple(Figure(**dict(o,members=tuple(o['members']))) for o in scene['objects'])
    return Canvas(objects,scene['revision'],scene['serial'],tuple(map(tuple,scene['bars'])))


def attributes(item, revision):
    return list(map(tuple,runtime.request('view',item=asdict(item),rev=revision)))


def context(s):
    return map(wire,s._data['context'])


def pending(data):
    value=data['pending']
    return (value[0],value[1],tuple(value[2])) if value else ()


@dataclass(frozen=True)
class State:
    _handle: runtime.Handle = field(compare=False,repr=False)
    _data: dict = field(repr=False)
    role_types: object = field(default=None,repr=False,compare=False)

    @classmethod
    def attach(cls,data,role_types=None):
        return cls(runtime.Handle(data.pop('id')),data,role_types)

    @classmethod
    def open(cls,nodes=()):
        """Application session with the same automatic layout as a new browser board."""
        return cls.attach(runtime.request('open',nodes=nodes))

    def prompt(self,text,syntax=None):
        return self._handle.call('prompt',text=text,sentences=sentences(syntax) if syntax else [])

    @classmethod
    def start(cls,scene=None):
        """Recorded fixtures with explicit positions and no automatic layout."""
        return cls.attach(runtime.request('start',scene=asdict(scene or Canvas())))

    @classmethod
    def load(cls, text, *, role_types=None):
        if not isinstance(text,str):text=bytes(text).decode('utf-8')
        return cls.attach(runtime.request('load',text=text),role_types)

    def dump(self):
        return self._handle.call('dump')

    def buffer(self):
        return self.dump().encode('utf-8')

    @cached_property
    def scene(self):
        return canvas(self._data['scene'])

    @cached_property
    def world(self):
        return World.projected(self._data)

    @property
    def focus(self):
        return self._data['focus']

    @property
    def pending(self):
        return pending(self._data)

    @property
    def names(self):
        return tuple(map(tuple,self._data['names']))

    @property
    def index(self):
        return self._data['index']

    @property
    def last(self):
        return self._data['last']

    @property
    def policy_text(self):
        return self._data['text']

    @cached_property
    def _history(self):
        return self._handle.call('history')

    @cached_property
    def initial(self):
        return canvas(self._history['initial'])

    @cached_property
    def back(self):
        return tuple((canvas(a),b) for a,b in self._history['back'])

    @cached_property
    def forward(self):
        return tuple((canvas(a),b) for a,b in self._history['forward'])

    def fixture(self,**patch):
        """Explicit perturbation for control tests only."""
        if 'world' in patch:patch['world']=asdict(patch['world'])
        return type(self).attach(self._handle.call('fixture',patch=patch),self.role_types)
