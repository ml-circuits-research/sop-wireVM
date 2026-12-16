"""Persistent, two-dimensional drawing state. No language model or text routing."""
from ..sop import parse
from collections import defaultdict
from dataclasses import dataclass, replace
from functools import lru_cache
import os, re
from math import isfinite, ceil, sqrt, cos, sin, pi
from .drawing_scene import ROOT, CAT, Scene, Item
from .drawing_svg import measure
from ..vm import Refused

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
STEP = 320
# Preserve single-pixel increments in a float32 SVG viewport.
MAX_EXTENT = (1 << 24) - 1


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
    ratio = SIZES[item.size]
    font = item.font or round(17*ratio)
    wide = max(round(156*ratio), measure(item.label,font)+42)
    if item.shape in BOOK['wide']:
        wide *= 2
    high = round(86*ratio)
    if item.shape in BOOK['equal']:
        high = wide
    return item.width or wide, item.height or high, font


def arrange(seq, objects, axis):
    """Layout a selection in stable order, preserving handles, links and the first centre."""
    n = len(seq)
    if n < 2 or len({o.id for o in seq}) != n:
        raise Refused('select at least two distinct nodes')
    w = max(dimensions(o)[0] for o in seq)
    h = max(dimensions(o)[1] for o in seq)
    dx,dy = max(STEP,w+48),max(STEP,h+48)
    if axis == 'row':
        cells = [(i*dx,0) for i in range(n)]
    elif axis == 'column':
        cells = [(0,i*dy) for i in range(n)]
    elif axis == 'grid':
        cols = ceil(sqrt(n))
        cells = [(i%cols*(w+96),i//cols*(h+88)) for i in range(n)]
    elif axis == 'ring' or axis == 'hub':
        hub = int(axis=='hub')
        count = n-hub
        gap = sqrt(w*w+h*h)+68
        radius = ceil(max(hub*gap,gap/(2*sin(pi/count)) if count>1 else gap))
        cells = [(0,0)]*hub
        for i in range(count):
            angle = 2*pi*i/count
            cells.append((round(radius*sin(angle)), -round(radius*cos(angle))))
    elif axis == 'tree' or axis == 'flow':
        # A breadth-first forest. In cycles the earliest remaining node starts the next component.
        children = {o.id:[] for o in seq}
        incoming = set()
        for o in objects:
            if o.start in children and o.end in children:
                children[o.start].append(o.end)
                incoming.add(o.end)
        levels = {}
        queue = [k for k in children if k not in incoming]
        levels.update(dict.fromkeys(queue,0))
        for root in [None,*children]:
            if root:
                if root in levels:
                    continue
                queue = [root]
                levels[root] = 0
            for node in queue:
                for child in children[node]:
                    if child not in levels:
                        levels[child] = levels[node]+1
                        queue.append(child)
        rows = defaultdict(list)
        for k,depth in levels.items():
            rows[depth].append(k)
        positions = {}
        for depth,keys in rows.items():
            for j,key in enumerate(keys):
                offset = 2*j-len(keys)+1
                positions[key] = ((offset*(w+76))//2,depth*(h+112)) if axis=='tree' else (
                                  depth*(w+128),(offset*(h+76))//2)
        cells = [positions[o.id] for o in seq]
    else:
        raise Refused('unsupported layout')
    x,y = seq[0].x-cells[0][0],seq[0].y-cells[0][1]
    return [replace(o,x=x+i,y=y+j) for o,(i,j) in zip(seq,cells)]


def numeric(raw, low, high, integral=False):
    try:
        n = float(raw)
    except (ValueError, TypeError):
        raise Refused('expected a number') from None
    if not isfinite(n) or not low <= n <= high or integral and n != int(n):
        raise Refused('number out of range')
    return int(n) if integral else n


@dataclass(frozen=True)
class Canvas(Scene):
    bars: tuple = ()

    def nodes(self):
        return [o for o in self.objects if o.kind == 'node']

    def add(self, kind, label, **kw):
        if kind != 'edge' or label:
            self.check_name(label)
        if kind == 'node':
            kw.setdefault('x', max((o.x for o in self.nodes()), default=-STEP)+STEP)
        key = 'obj'+str(self.serial+1)
        fig = Figure(key, kind, label, **kw)
        return replace(self, objects=(*self.objects,fig), revision=self.revision+1, serial=self.serial+1), key

    def update(self, *figures):
        changes = {o.id:o for o in figures}
        return replace(self, objects=tuple(changes.get(o.id,o) for o in self.objects),
                       revision=self.revision+1), figures[0].id

    def fresh(self, base):
        labels = {o.label.casefold() for o in self.objects}
        i = 1
        while True:
            label = base if i == 1 else f'{base} {i}'
            if label.casefold() not in labels:
                return label
            i += 1

    def delete(self, item):
        removed = {item.id}
        remaining = []
        for obj in self.objects:
            if obj == item or item.id in (obj.start,obj.end):
                continue
            if item.id in obj.members:
                members = tuple(k for k in obj.members if k not in removed)
                if len(members) < 2:
                    continue
                obj = replace(obj,members=members)
            remaining.append(obj)
        return replace(self, objects=tuple(remaining), revision=self.revision+1), item.id

    def edit(self, op, a):
        if op=='shift' or op=='bend':
            n = numeric(a['distance'],1,100000,True)
            dx,dy = OFFSETS.get(a['direction'],(0,0))
            if not dx and not dy:
                raise Refused('unknown direction')
            if op=='shift':
                item = self.get(a['target'],'node')
                return self.edit('at',dict(target=item.id,x=item.x+n*dx,y=item.y+n*dy))
            edge = self.get(a['edge'],'edge')
            if len(edge.route.split())>1:
                raise Refused('choose a bend first')
            if edge.route:
                x,y = map(int,edge.route.split(','))
            else:
                a0,b0 = self.get(edge.start),self.get(edge.end)
                x,y = (a0.x+b0.x+1)//2,(a0.y+b0.y+1)//2
            return self.edit('set',dict(target=edge.id,property='route',value=f'{x+n*dx},{y+n*dy}'))
        if op=='stretch':
            item = self.get(a['target'],'node')
            n = numeric(a['distance'],1,100000,True)
            spec = BOOK['stretch'].get(a['change'])
            if not spec:
                raise Refused('unknown resize')
            dw,dh,anchor = map(int,spec.split())
            w,h,_ = dimensions(item)
            x = numeric(item.x+(anchor*n*dw+1)//2,-100000,100000,True)
            y = numeric(item.y+(anchor*n*dh+1)//2,-100000,100000,True)
            sized,_ = self.edit('dimensions',dict(target=item.id,width=w+n*dw,height=h+n*dh))
            return self.changed(replace(sized.get(item.id),x=x,y=y))
        if op == 'shape':
            kind = BOOK['shape'].get(a['shape'].casefold())
            if not kind:
                raise Refused('unknown shape')
            return self.add('node',self.fresh(a['shape'].capitalize()),shape=kind)
        if op == 'set':
            item = self.get(a['target'])
            prop, val = a['property'], a['value']
            if item.kind == 'edge' and (prop=='tail' or prop=='tip'):
                return self.changed(replace(item,**{prop:None if val=='auto' else numeric(BOOK.get('compass',{}).get(val,val),0,359,True)}))
            if item.kind == 'edge' and prop=='route':
                if val=='auto':
                    return self.changed(replace(item,route=''))
                if not re.fullmatch(r'-?\d+,-?\d+( -?\d+,-?\d+)*',val):
                    raise Refused('use x,y pairs for the bends')
                for v in re.split('[ ,]',val):
                    numeric(v,-100000,100000,True)
                for pair in val.split():
                    x,y = map(int,pair.split(','))
                    if any(2*abs(n.x-x)<dimensions(n)[0] and 2*abs(n.y-y)<dimensions(n)[1] for n in self.nodes()):
                        raise Refused('place bends outside nodes')
                return self.changed(replace(item,route=val))
            if prop == 'font' and item.kind == 'node':
                return self.changed(replace(item,font=0 if val=='auto' else numeric(val,1,MAX_EXTENT,True)))
            if prop == 'background' and item.kind != 'edge' and val == 'auto':
                return self.changed(replace(item,background=''))
            if prop == 'label' and item.kind == 'edge' and val == '':
                return self.changed(replace(item,label=''))
            if prop == 'shape' and item.kind == 'node':
                shape = BOOK['shape'].get(val.casefold())
                if not shape:
                    raise Refused('unknown shape')
                return self.changed(replace(item, shape=shape, width=0, height=0))
            if (prop=='colour' or prop=='background') and val.casefold() in INK:
                if item.kind == 'edge' and prop == 'background':
                    raise Refused('no edge background')
                return self.changed(replace(item,**{prop:val.casefold()}))
            if prop == 'size' and item.kind == 'node' and val in SIZES:
                return self.changed(replace(item,size=val,width=0,height=0))
            if prop == 'style':
                a = dict(a,value=val.casefold())
        if op == 'delete':
            return self.delete(self.get(a['target']))
        if op=='reverse' or op=='reconnect':
            edge = self.get(a['edge'],'edge')
            if op == 'reverse':
                return self.changed(replace(edge,start=edge.end,end=edge.start,tail=edge.tip,tip=edge.tail,
                                            route=' '.join(reversed(edge.route.split()))))
            src = self.get(a['start'],'node')
            if src.id == edge.end:
                raise Refused('self link')
            return self.changed(replace(edge,start=src.id))
        if op=='layout':
            seq = [self.get(k,'node') for k in a['members']]
            return self.update(*arrange(seq,self.objects,a['axis']))
        if op=='bar':
            name = a['label'].strip()
            if not name or len(name)>40 or not name.isprintable():
                raise Refused('bad label')
            bars = dict(self.bars)
            bars[name] = numeric(a['amount'],0,1e9)
            return replace(self,bars=tuple(bars.items()),revision=self.revision+1), None
        if op=='clear' or op=='clear-chart':
            return replace(self,objects=() if op=='clear' else self.objects,
                           bars=(),revision=self.revision+1), None
        match op:
            case 'at' | 'scale' | 'dimensions' | 'copy' | 'move' | 'place' | 'swap':
                pass
            case _:
                return super().edit(op,a)
        item = self.get(a['target'],'node')
        if op == 'copy':
            return self.add('node', self.fresh(item.label+' copy'),shape=item.shape,colour=item.colour,
                            background=item.background,size=item.size,width=item.width,height=item.height,font=item.font,y=item.y)
        if op == 'scale':
            d = int(BOOK['delta'].get(a['direction'],0))
            if not d:
                raise Refused('unknown scale direction')
            i = list(SIZES).index(item.size)+d
            if not item.width and 0 <= i < len(SIZES):
                return self.changed(replace(item,size=list(SIZES)[i]))
            w,h = (round(v*1.25**d) for v in dimensions(item)[:2])
            if max(w,h)>MAX_EXTENT:
                raise Refused('SVG pixel precision exceeded')
            return self.changed(replace(item,width=w,height=h))
        if op == 'dimensions':
            w,h = numeric(a['width'],1,MAX_EXTENT,True),numeric(a['height'],1,MAX_EXTENT,True)
            if (item.shape=='circle' or item.shape=='square') and w != h:
                raise Refused('equal sides required')
            return self.changed(replace(item,width=w,height=h))
        if op == 'at':
            x,y = numeric(a['x'],-100000,100000,True),numeric(a['y'],-100000,100000,True)
            return self.changed(replace(item,x=x,y=y))
        if op == 'swap':
            other = self.get(a['other'],'node')
            if other == item:
                raise Refused('same node')
            return self.update(replace(item,x=other.x,y=other.y),replace(other,x=item.x,y=item.y))
        origin = self.get(a['anchor'],'node') if op == 'place' else item
        if op == 'place' and origin == item:
            raise Refused('self placement')
        rel = a.get('relation',a.get('position'))
        if op=='move' and rel not in OFFSETS:
            xs,ys = zip(*((o.x,o.y) for o in self.nodes()))
            limits = dict(bottom=(item.x,max(ys)+STEP),top=(item.x,min(ys)-STEP),
                          farleft=(min(xs)-STEP,item.y),farright=(max(xs)+STEP,item.y))
            if rel not in limits:
                raise Refused('unknown direction')
            x,y = limits[rel]
            return self.changed(replace(item,x=x,y=y))
        if rel not in OFFSETS or (op=='move' and OFFSETS[rel]==(0,0)):
            raise Refused('unknown direction')
        dx,dy = OFFSETS[rel]
        x = item.x if rel == 'row' else origin.x+dx*STEP
        y = item.y if rel == 'column' else origin.y+dy*STEP
        occupied = {(o.x,o.y) for o in self.nodes() if o != item}
        while (x,y) in occupied:
            x += (dx or int(rel=='row'))*STEP
            y += (dy or int(rel=='column'))*STEP
        return self.changed(replace(item,x=x,y=y))
