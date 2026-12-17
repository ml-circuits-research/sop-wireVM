"""Persistent, two-dimensional drawing state. No language model or text routing."""
from ..sop import parse
from collections import defaultdict
from dataclasses import dataclass, asdict
from functools import lru_cache
import os
from . import runtime
from .drawing_scene import ROOT, CAT, Scene, Item

BOOK = defaultdict(dict)
CATALOG = parse((ROOT/'worlds/editor/catalog.sop').read_text())
V2 = os.environ.get('WIREVM_EDITOR_VERSION','1') == '2'
if V2:
    CATALOG = [*CATALOG,*parse((ROOT/'worlds/editor/gestures.sop').read_text())]
DIALOGUE = os.environ.get('WIREVM_EDITOR_DIALOGUE')=='1'
if DIALOGUE:
    if not V2:raise ValueError('Dialogue requires the current drawing tools')
    CATALOG = [*CATALOG,*parse((ROOT/'worlds/editor/conversation.sop').read_text())]
    if os.environ.get('WIREVM_EDITOR_REFERENCES')=='1':
        CATALOG = [*CATALOG,*parse((ROOT/'worlds/editor/references.sop').read_text())]
PUBLIC = tuple(w for w in CATALOG if w.type!='draw.entry')
for w in CATALOG:
    if w.type=='draw.entry':
        BOOK[w.get('category')][w.get('name')] = w.get('content')
INK = CAT['colour'] | BOOK['colour']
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
