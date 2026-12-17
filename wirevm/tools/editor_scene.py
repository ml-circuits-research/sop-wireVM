"""Persistent, two-dimensional drawing state. No language model or text routing."""
import json
from ..sop import parse
from collections import defaultdict
from dataclasses import dataclass, asdict
from functools import lru_cache
from . import runtime
from .drawing_scene import ROOT, CAT, Scene, Item, INK

BOOK = defaultdict(dict)
APPLICATION=json.loads((ROOT/'worlds/editor/application.json').read_text())
CATALOG=[w for name in APPLICATION['catalogs']
         for w in parse((ROOT/'worlds/editor'/(name+'.sop')).read_text())]
PUBLIC = tuple(w for w in CATALOG if w.type!='vm.entry')
for w in CATALOG:
    if w.type=='vm.entry':
        BOOK[w.get('category')][w.get('name')] = w.get('content')
SIZES = {k:float(v) for k,v in BOOK['scale'].items()}
OFFSETS = {k:tuple(map(int,v.split())) for k,v in BOOK['direction'].items()}
@dataclass(frozen=True)
class Figure(Item):
    x: int = 0
    y: int = 0
    width: int = 0
    height: int = 0
    font: int = 0
    tail: int | None = None
    tip: int | None = None
    route: str = ''


@lru_cache(32768)
def dimensions(item):
    return tuple(runtime.request("dimensions",item=asdict(item)))


@dataclass(frozen=True)
class Canvas(Scene):
    """Read model and fixture builder. Even standalone edits use the portable engine."""
    bars: tuple = ()

    def nodes(self):
        return [o for o in self.objects if o.kind == 'node']

    def _result(self,op,**fields):
        from .session_client import canvas
        state,key=runtime.request(op,scene=asdict(self),**fields)
        return canvas(state),key

    def add(self,kind,label,**kw):
        return self._result('add',kind=kind,label=label,attrs=kw)

    def edit(self,op,a):
        return self._result('edit',name=op,args=a)
