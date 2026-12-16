"""Deterministic horizontal layout with orthogonal lanes for directed connections."""
from functools import lru_cache
from xml.etree import ElementTree as ET
from PIL import ImageFont
from .drawing_scene import CAT


@lru_cache(24)
def font(size):
    return ImageFont.truetype('DejaVuSans.ttf',size)


def measure(text,size):
    return int(font(size).getlength(text)+.999)


def element(root,tag,**attrs):
    return ET.SubElement(root,tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})


def box(root,x,y,w,h,fill,stroke,rx,**attrs):
    return element(root,'rect',x=x,y=y,width=w,height=h,rx=rx,fill=fill,stroke=stroke,stroke_width=2,**attrs)


def label(root,value,x,y,size,ink):
    el=element(root,'text',x=x,y=y,fill=ink,font_family='DejaVu Sans',font_size=size,text_anchor='middle')
    el.text=value


def tint(ink):
    return '#'+''.join(f'{round(255*.91+.09*int(ink[i:i+2],16)):02x}' for i in (1,3,5))


@lru_cache(2048)
def render(scene):
    nodes=[o for o in scene.objects if o.kind=='node']
    edges=[o for o in scene.objects if o.kind=='edge']
    groups=[o for o in scene.objects if o.kind=='group']
    membership={k:g for g in groups for k in g.members}
    # Column spans for each group are contiguous. Each edge has a separate upper lane.
    top=70+66*len(edges)
    margin=max([48]+[measure(o.label,16)//2+24 for o in edges])
    pos={}
    frames={}
    x=margin
    for obj in nodes:
        if obj.id in pos:
            continue
        group=membership.get(obj.id)
        block=[n for n in nodes if n.id in group.members] if group else [obj]
        left=x
        for item in block:
            ratio=float(CAT['size'][item.size])
            size=round(19*ratio)
            w=max(round(148*ratio),measure(item.label,size)+60)
            h=round(78*ratio)
            pos[item.id]=(x,top+(106-h)//2,w,h,size)
            x+=w+46
        if group:
            w=max(x-46-left+48,measure(group.label,16)+52)
            frames[group.id]=(left-24,top-20,w,174)
            x=left+w+36
        else:
            x+=38
    width=max(320,x-84+margin)
    height=top+(194 if groups else 156)
    root=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width=str(width),height=str(height),
                    viewBox=f'0 0 {width} {height}')
    element(root,'rect',width=width,height=height,fill='#fafbfd')
    palette=CAT['colour']
    for group in groups:
        g=element(root,'g',id=group.id,data_kind=group.kind,data_members=' '.join(group.members))
        x,y,w,h=frames[group.id]
        fill=palette.get(group.background,'#e9eef6')
        ink=palette[group.colour] if group.colour!='grey' else '#455875'
        box(g,x,y,w,h,fill,ink,20,stroke_dasharray='6 5')
        label(g,group.label,x+w//2,y+h-17,16,'#ffffff' if group.background else '#344967')
    for item in nodes:
        x,y,w,h,size=pos[item.id]
        g=element(root,'g',id=item.id,data_kind=item.kind)
        ink=palette[item.colour]
        box(g,x,y,w,h,palette.get(item.background,tint(ink)),ink,CAT['shape'][item.shape])
        label(g,item.label,x+w//2,y+h//2+round(size*.34),size,'#ffffff' if item.background else '#13243a')
    for index,edge in enumerate(edges):
        g=element(root,'g',id=edge.id,data_kind=edge.kind,data_from=edge.start,data_to=edge.end)
        a,b=pos[edge.start],pos[edge.end]
        x0,x1=a[0]+a[2]//2,b[0]+b[2]//2
        y0,y1=a[1],b[1]
        lane=top-62-66*index
        ink=palette[edge.colour]
        line=element(g,'polyline',points=f'{x0},{y0} {x0},{lane} {x1},{lane} {x1},{y1-9}',
                     fill='none',stroke=ink,stroke_width=3,stroke_linejoin='round')
        if edge.style!='solid':
            line.set('stroke-dasharray',CAT['style'][edge.style]+' 5')
        element(g,'polygon',points=f'{x1-7},{y1-13} {x1},{y1} {x1+7},{y1-13}',fill=ink)
        if edge.label:
            label(g,edge.label,(x0+x1)//2,lane-12,16,'#273d58')
    return ET.tostring(root,encoding='unicode')
