"""Render the staged 2D scene. Check the actual SVG before accepting an edit."""
from functools import lru_cache
from .editor_geometry import polygon, connector, midpoint
from itertools import combinations
from xml.etree import ElementTree as ET
from .drawing_svg import element, box, label, tint, measure
from .drawing_check import contrast, apart
from .editor_scene import INK, BOOK, dimensions


def text_colour(fill):
    return max(dict.fromkeys([INK['white'],INK['black'], '#000000']),key=lambda c:contrast(c,fill))


def bounds(o):
    w,h,_ = dimensions(o)
    return o.x-w//2,o.y-h//2,o.x+(w+1)//2,o.y+(h+1)//2


def shape(g,o,fill,ink):
    w,h,size = dimensions(o)
    x,y = o.x,o.y
    attrs = dict(fill=fill,stroke=ink,stroke_width=2)
    if BOOK['primitives'][o.shape]=='oval':
        element(g,'ellipse',cx=x,cy=y,rx=w/2,ry=h/2,**attrs)
    elif BOOK['primitives'][o.shape]=='box':
        box(g,x-w//2,y-h//2,w,h,fill,ink,14 if o.shape=='rounded' else 0)
    else:
        def points(key):
            return ' '.join(f'{x},{y}' for x,y in polygon(o,BOOK[key].get(o.shape)))
        element(g,'polygon',points=points('outline'),**attrs)
        if o.shape in BOOK['detail']:
            element(g,'polyline',points=points('detail'),fill='none',stroke=ink,stroke_width=2)
    label(g,o.label,x,y+round(size*.34),size,text_colour(fill))


def dataset_path(edge,scene):
    """Byte-exact polyline generation for the signed editor-v1 training traces only."""
    a,b = scene.get(edge.start),scene.get(edge.end)
    dx,dy = b.x-a.x,b.y-a.y
    side = 1 if dx>0 else -1
    vertical = 1 if dy>0 else -1
    aw,ah,_ = dimensions(a)
    bw,bh,_ = dimensions(b)
    if abs(dx)>abs(dy):
        p,q = (a.x+side*(aw//2),a.y),(b.x-side*(bw//2),b.y)
        middle = (p[0]+q[0])//2
        path = [p,(middle,p[1]),(middle,q[1]),q]
        if any(min(a.x,b.x)<o.x<max(a.x,b.x) and abs(o.y-a.y)<dimensions(o)[1]//2+8
               for o in scene.nodes()):
            lane = min(bounds(o)[1] for o in scene.nodes())-60
            path = [(a.x,a.y-ah//2),(a.x,lane),(b.x,lane),(b.x,b.y-bh//2)]
    else:
        p,q = (a.x,a.y+vertical*(ah//2)),(b.x,b.y-vertical*(bh//2))
        middle = (p[1]+q[1])//2
        path = [p,(p[0],middle),(q[0],middle),q]
        if any(min(a.y,b.y)<o.y<max(a.y,b.y) and abs(o.x-a.x)<dimensions(o)[0]//2+8
               for o in scene.nodes()):
            lane = min(bounds(o)[0] for o in scene.nodes())-60
            path = [(a.x-aw//2,a.y),(lane,a.y),(lane,b.y),(b.x-bw//2,b.y)]
    return path


def arrow(g,edge,path,version):
    attrs = dict(fill='none',stroke=INK[edge.colour],stroke_width=3,marker_end='url(#arrow)')
    if edge.style!='solid':
        attrs['stroke_dasharray'] = '7 5' if edge.style=='dashed' else '2 5'
    element(g,'polyline',points=' '.join(f'{x},{y}' for x,y in path),**attrs)
    if edge.label:
        if version==1:
            x,y = (sum(pair)//2 for pair in zip(*path[1:3]))
        else:
            x,y = midpoint(path)
        w = measure(edge.label,15)+10
        box(g,x-w//2,y-14,w,26,'#ffffff','none',5)
        label(g,edge.label,x,y+5,15,'#101522')


@lru_cache(4096)
def render(scene,version=2):
    positions = {o.id:bounds(o) for o in scene.nodes()}
    pad = max([130]+[measure(o.label,16)+50 for o in scene.objects if o.kind!='node'])
    route = dataset_path if version==1 else connector
    paths = {o.id:route(o,scene) for o in scene.objects if o.kind=='edge'}
    rects = list(positions.values())
    if version!=1:
        rects.extend((x,y,x,y) for path in paths.values() for x,y in path)
    left,top,right,bottom = zip(*(rects or [(0,0,120,60)]))
    x,y = min(left)-pad,min(top)-pad
    w,h = max(right)+pad-x,max(bottom)+pad-y
    if scene.bars:
        w = max(w, max(measure(k,16) for k,_ in scene.bars)+540)
        h += 40*len(scene.bars)+40
    root = ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width=str(w),height=str(h),
                      viewBox=f'{x} {y} {w} {h}')
    element(root,'rect',x=x,y=y,width=w,height=h,fill='#fafbfd')
    marker = element(element(root,'defs'),'marker',id='arrow',markerWidth=8,markerHeight=8,
                     refX=7,refY=4,orient='auto')
    element(marker,'path',d='M0 0 L7 4 L0 8 Z',fill='#334155')
    for o in sorted(scene.objects,key=lambda k: dict(group=0,edge=1,node=2)[k.kind]):
        g = element(root,'g',id=o.id,data_kind=o.kind)
        ink = INK[o.colour]
        fill = INK.get(o.background,tint(ink))
        if o.kind=='group':
            g.set('data-members',' '.join(o.members))
            l,t,r,b = zip(*(positions[k] for k in o.members))
            box(g,min(l)-18,min(t)-18,max(r)-min(l)+36,max(b)-min(t)+60,fill,ink,12,stroke_dasharray='6 5')
            label(g,o.label,(min(l)+max(r))//2,max(b)+29,16,text_colour(fill))
        elif o.kind=='edge':
            g.set('data-from',o.start)
            g.set('data-to',o.end)
            arrow(g,o,paths[o.id],version)
        else:
            g.set('data-shape',o.shape)
            shape(g,o,fill,ink)
    if scene.bars:
        largest = max(1,max(v for _,v in scene.bars))
        for i,(key,value) in enumerate(scene.bars):
            g = element(root,'g',data_kind='bar',data_label=key,data_value=value)
            tx,ty = x+w-440,max(bottom)+pad+40*i
            element(g,'text',x=tx-10,y=ty+14,font_size=16,text_anchor='end').text=key
            width = round(value/largest*320)
            box(g,tx,ty,width,18,'#1759ab','none',2)
            element(g,'text',x=tx+width+10,y=ty+14,font_size=15).text=f'{value:g}'
    return ET.tostring(root,encoding='unicode')


@lru_cache(4096)
def check(svg, scene):
    root = ET.fromstring(svg)
    for e in root.iter():
        e.tag = e.tag.rsplit('}',1)[-1]
    items = {g.get('id'):g for g in root.findall('g') if g.get('id')}
    if set(items)!={o.id for o in scene.objects}:
        return ('object mismatch',)
    errors = []
    for a,b in combinations(scene.nodes(),2):
        if not apart(bounds(a),bounds(b),8):
            errors.append('overlap '+a.id+' '+b.id)
    for o in scene.objects:
        g = items[o.id]
        if g.get('data-kind')!=o.kind or g.findtext('text','')!=o.label:
            errors.append('identity '+o.id)
        if o.kind=='node':
            w,h,size = dimensions(o)
            if g.get('data-shape')!=o.shape or g[0].get('stroke')!=INK[o.colour]:
                errors.append('appearance '+o.id)
            if w<measure(o.label,size)+8 or h<size+6:
                errors.append('label overflow '+o.id)
            if contrast(g[0].get('fill'),g.find('text').get('fill'))<4.5:
                errors.append('contrast '+o.id)
        if o.kind=='group' and g.get('data-members').split()!=list(o.members):
            errors.append('membership '+o.id)
        if o.kind=='edge':
            if (g.get('data-from'),g.get('data-to'))!=(o.start,o.end) or g.find('polyline') is None:
                errors.append('connection '+o.id)
    if tuple((g.get('data-label'),float(g.get('data-value'))) for g in root.findall('g')
             if g.get('data-kind')=='bar')!=scene.bars:
        errors.append('chart mismatch')
    return tuple(errors)
