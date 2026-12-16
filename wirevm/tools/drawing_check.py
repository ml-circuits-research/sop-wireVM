"""Check actual SVG primitives in the editor's supported subset, without a scene or goal."""
from functools import lru_cache
from itertools import combinations
from xml.etree import ElementTree as ET
from PIL import ImageFont

GAP=12
MIN_CONTRAST=4.5


def lum(shade):
    def convert(c):
        return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    if len(shade)!=7 or not shade.startswith('#'):
        raise ValueError('unknown pigment')
    return sum(
        w*convert(int(shade[1+2*i:3+2*i],16)/255) for i,w in enumerate((.2126,.7152,.0722)))


def contrast(a,b):
    x,y=sorted((lum(a),lum(b)))
    return (y+.05)/(x+.05)


def points(element):
    return [tuple(map(int,p.split(','))) for p in element.attrib['points'].split()]


def contains(box,inner,gap=0):
    x,y,r,b=box
    l,t,u,v=inner
    return x+gap<=l<=u<=r-gap and y+gap<=t<=v<=b-gap


def apart(a,b,gap=0):
    return a[2]+gap<=b[0] or b[2]+gap<=a[0] or a[3]+gap<=b[1] or b[3]+gap<=a[1]


def border(p,box):
    x,y=p
    l,t,r,b=box
    return l<=x<=r and t<=y<=b and (x in (l,r) or y in (t,b))


@lru_cache(32)
def face(size):
    return ImageFont.truetype('DejaVuSans.ttf',size)


def inspect(root):
    errors=[]
    def require(ok,key):
        if not ok:
            errors.append(key)
    for el in root.iter():
        el.tag=el.tag.rsplit('}',1)[-1]
        if el.tag not in ALLOWED or 'transform' in el.attrib or 'style' in el.attrib:
            raise ValueError('unexpected drawing primitive')
    page=tuple(map(int,root.attrib['viewBox'].split()))
    require(page==(0,0,int(root.attrib['width']),int(root.attrib['height'])),'page')
    background=root.find('rect').attrib['fill']
    objects=root.findall('g')
    ids=[o.attrib['id'] for o in objects]
    require(len(ids)==len(set(ids)),'duplicate id')
    nodes={}
    labels=[]
    frames=[]
    edges=[]
    for o,key in zip(objects,ids):
        kind=o.attrib['data-kind']
        shade=background
        bbox=page
        if kind=='edge':
            edges.append(o)
        else:
            if kind!='node' and kind!='group':
                raise ValueError('unexpected object')
            attrs=o.find('rect').attrib
            x,y,w,h=[int(attrs[k]) for k in RECT]
            bbox=(x,y,x+w,y+h)
            shade=attrs['fill']
            require(w>0 and h>0 and contains(page,bbox,1),'outside '+key)
            if kind=='node':
                nodes[key]=bbox
            else:
                frames.append((bbox,set(o.attrib['data-members'].split())))
            require(len(o.findall('text'))==1,'missing text '+key)
        for txt in o.findall('text'):
            a=txt.attrib
            size=int(a['font-size'])
            if not 1<=size<=128:
                raise ValueError('bad font size')
            x,y=int(a['x']),int(a['y'])
            l,t,r,b=face(size).getbbox(txt.text or '',anchor='ms')
            text_box=(x+l,y+t,x+r,y+b)
            require(bool(txt.text) and contains(bbox,text_box,3),'text outside '+key)
            require(contrast(a['fill'],shade)>=MIN_CONTRAST,'low contrast '+key)
            labels.append((key,text_box))
    for a,b in combinations(nodes.values(),2):
        require(apart(a,b,GAP),'node overlap')
    for (a,_),(b,_) in combinations(frames,2):
        require(apart(a,b,GAP),'group overlap')
    for frame,members in frames:
        require(members<=nodes.keys(),'missing group member')
        for k,bounds in nodes.items():
            require(contains(frame,bounds,GAP) if k in members else apart(frame,bounds,GAP),'membership '+k)
    for key,txt in labels:
        for k,rect in nodes.items():
            if k!=key:
                require(apart(txt,rect),'text on node '+k)
    for (_,a),(_,b) in combinations(labels,2):
        require(apart(a,b),'labels overlap')
    for edge in edges:
        a,b=edge.attrib['data-from'],edge.attrib['data-to']
        path=points(edge.find('polyline'))
        tip=points(edge.find('polygon'))
        require(len(path)>=2 and len(tip)==3 and a!=b,'bad arrow')
        require(border(path[0],nodes[a]) and border(tip[1],nodes[b]),'arrow endpoint')
        require(all(contains(page,p+p) for p in path+tip),'arrow outside')
        require(path[-1][0]==tip[1][0] and tip[0][1]<=path[-1][1]<tip[1][1]
                and tip[0][0]<tip[1][0]<tip[2][0],'detached tip')
        path.append(tip[1])
        for (x,y),(u,v) in zip(path,path[1:]):
            require(x==u or y==v,'non-orthogonal')
            line=(min(x,u),min(y,v),max(x,u),max(y,v))
            for k,rect in nodes.items():
                require(apart(line,rect),'through node '+k)
            for name,txt in labels:
                require(apart(line,txt,2),'through text '+name)
    return tuple(errors)


RECT=tuple(dict(x=0,y=0,width=0,height=0))
ALLOWED=frozenset(dict(svg=1,rect=1,text=1,polyline=1,polygon=1,g=1))


@lru_cache(2048)
def issues(svg):
    try:
        return inspect(ET.fromstring(svg))
    except (ET.ParseError,ValueError,AttributeError,IndexError,TypeError,KeyError):
        return ('invalid SVG',)
