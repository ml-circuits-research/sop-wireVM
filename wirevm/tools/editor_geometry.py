"""Connector geometry for the editor, mirrored in browser/editor-geometry.mjs."""
from heapq import heappush, heappop
from itertools import count, pairwise
from math import sin, cos, radians, hypot, pi, sqrt, inf, dist
from .editor_scene import BOOK, dimensions


def polygon(o, custom=None):
    w,h,_ = dimensions(o)
    if custom:
        for point in custom.split():
            x,y = map(int,point.split(','))
            yield round(o.x+w*(x-50)/100),round(o.y+h*(y-50)/100)
        return
    n = dict(star=10,triangle=3,diamond=4,pentagon=5,hexagon=6,octagon=8)[o.shape]
    for i in range(n):
        theta = 2*pi*i/n
        r = .51 if o.shape=='star' and i%2 else 1
        yield round(o.x+w/2*r*sin(theta)),round(o.y-h/2*r*cos(theta))


def rect(o,pad=0):
    w,h,_ = dimensions(o)
    return o.x-w/2-pad,o.y-h/2-pad,o.x+w/2+pad,o.y+h/2+pad


def port(o,degrees):
    dx,dy = cos(radians(degrees)),sin(radians(degrees))
    w,h,_ = dimensions(o)
    a,b = w/2,h/2
    edge = min(a/abs(dx) if dx else inf,b/abs(dy) if dy else inf)
    t = edge
    if BOOK['primitives'][o.shape]=='oval':
        t = 1/hypot(dx/a,dy/b)
    if o.shape=='rounded':
        r = min(14,a,b)
        x,y = a-r,b-r
        if abs(dx)*edge>x and abs(dy)*edge>y:
            m = x*abs(dx)+y*abs(dy)
            t = m+sqrt(max(0,m*m-x*x-y*y+r*r))
    if BOOK['primitives'][o.shape]=='polygon':
        points = list(polygon(o,BOOK['outline'].get(o.shape)))
        t = 0
        for (x,y),(u,v) in pairwise(points+points[:1]):
            d = dx*(v-y)-dy*(u-x)
            if abs(d)<1e-8:
                continue
            f = ((x-o.x)*dy-(y-o.y)*dx)/d
            if -1e-7<=f<=1.0000001:
                t = max(t,((x-o.x)*(v-y)-(y-o.y)*(u-x))/d)
    return [(round(o.x+dx*k),round(o.y+dy*k)) for k in (t,edge+18)]


def clear(p,q,boxes):
    for box in boxes:
        enter,leave = 0.,1.
        for k in range(2):
            d = q[k]-p[k]
            if not d:
                if p[k]<=box[k] or p[k]>=box[k+2]:
                    break
            else:
                a,b = (box[k]-p[k])/d,(box[k+2]-p[k])/d
                enter,leave = max(enter,min(a,b)),min(leave,max(a,b))
        else:
            if enter<leave:
                return False
    return True


def between(p,q,boxes,manual):
    if (manual or p[0]==q[0] or p[1]==q[1]) and clear(p,q,boxes):
        return [p,q]
    for m in ((p[0],q[1]),(q[0],p[1])):
        if clear(p,m,boxes) and clear(m,q,boxes):
            return [p,m,q]
    axes = [sorted({p[i],q[i]}|{v for box in boxes for v in box[i::2]}) for i in range(2)]
    queue = [(0,0,0,p,-1,[p])]
    serial,visited = count(1),set()
    while queue:
        _,_,cost,cur,axis,path = heappop(queue)
        if cur==q:
            return path
        if (cur,axis) in visited:
            continue
        visited.add((cur,axis))
        for i,grid in enumerate(axes):
            for step in (-1,1):
                j = grid.index(cur[i])+step
                if not 0<=j<len(grid):
                    continue
                n = (cur[0],grid[j]) if i else (grid[j],cur[1])
                if (n,i) in visited or not clear(cur,n,boxes):
                    continue
                g = cost+dist(cur,n)+(0 if axis<0 or i==axis else 16)
                heappush(queue,(g+dist(n,q),-next(serial),g,n,i,path+[n]))


def connector(o,scene):
    a,b = scene.get(o.start),scene.get(o.end)
    boxes = [rect(x,6) for x in scene.nodes()]
    tight = [rect(x) for x in scene.nodes()]
    turns = [tuple(map(int,v.split(','))) for v in o.route.split()]
    turns = [p for p in turns if clear(p,p,tight)]
    def end(node,angle,toward):
        x,y = toward[0]-node.x,toward[1]-node.y
        side = (0 if x>0 else 180) if abs(x)>abs(y) else (90 if y>0 else 270)
        return port(node,angle if angle is not None else side)
    p,u = end(a,o.tail,turns[0] if turns else (b.x,b.y))
    q,v = end(b,o.tip,turns[-1] if turns else (a.x,a.y))
    if not turns and (p[0]==q[0] or p[1]==q[1]) and clear(p,q,tight):
        return [p,q]
    path = [p]
    for start,stop in pairwise([u,*turns,v]):
        leg = between(start,stop,boxes,turns) or between(start,stop,tight,turns) or [start,stop]
        for point in leg:
            if point!=path[-1]:
                path.append(point)
    result = []
    for point in path+[q]:
        if len(result)>1:
            r,s = result[-2:]
            if (r[0]==s[0]==point[0] or r[1]==s[1]==point[1]) and s not in turns and dist(r,point)>=dist(r,s):
                result.pop()
        result.append(point)
    return result


def midpoint(path):
    half = sum(dist(p,q) for p,q in pairwise(path))/2
    for p,q in pairwise(path):
        length = dist(p,q)
        if half<=length and length:
            return tuple(round(v+(q[i]-v)*half/length) for i,v in enumerate(p))
        half -= length
    return path[0]
