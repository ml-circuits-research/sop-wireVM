"""Local editor. Its objects are separate from the policy and have stable handles."""
import csv
from dataclasses import dataclass, replace
from pathlib import Path
from collections import defaultdict

from ..vm import Refused
from ..sop import parse

ROOT=Path(__file__).resolve().parents[2]
def palette():
    """Imported CSS names and aliases, with the application's contrast-adjusted strokes."""
    colours=parse((ROOT/'worlds/k.colours/shards/colours-css.sop').read_text())
    names={w.id:w.get('name') for w in colours if w.type=='k.colours.colour'}
    aliases={w.id:w for w in colours if w.type=='core.word' and w.get('of')=='k.colours.colour.name'}
    ink,base={},{}
    with (ROOT/'worlds/editor/palette.csv').open() as f:
        for row in csv.DictReader(f):
            name=names[row['reference']]
            if name in ink or row['base'] not in ('0','1'):
                raise ValueError('Invalid palette row '+str(row))
            ink[name]=row['stroke']
            if row['base']=='1':base[name]=ink[name]
            if row['alias']:
                alias=aliases[row['alias']]
                if alias.get('means')!=name:raise ValueError('Unrelated colour alias')
                for word in alias.all('text'):
                    if word in ink:raise ValueError('Duplicate colour '+word)
                    ink[word]=ink[name]
    return ink,base


CAT=defaultdict(dict)
INK,CAT['colour']=palette()
with (ROOT/'worlds/drawing/catalog.csv').open() as fh:
    for row in csv.DictReader(fh):
        CAT[row['kind']][row['key']]=row['value']


@dataclass(frozen=True)
class Item:
    id:str
    kind:str
    label:str
    colour:str='grey'
    background:str=''
    size:str='medium'
    shape:str='rounded'
    style:str='solid'
    members:tuple=()
    start:str=''
    end:str=''


@dataclass(frozen=True)
class Scene:
    objects:tuple=()
    revision:int=0
    serial:int=0

    @classmethod
    def initial(cls,nodes):
        scene=cls()
        for label,shade in nodes:
            if shade not in CAT['colour']:
                raise ValueError(shade)
            scene,_=scene.add('node',label,colour=shade)
        return replace(scene,revision=0)

    def get(self,key,kind=None):
        for item in self.objects:
            if item.id==key and (not kind or kind==item.kind):
                return item
        raise Refused('unknown or stale object')

    def find(self,description):
        s=description.casefold()
        return tuple(o.id for o in self.objects if o.label.casefold()==s or (o.kind=='node' and o.colour==s))

    def check_name(self,name,except_id=None):
        if not name.strip() or len(name)>80 or not name.isprintable():
            raise Refused('invalid label')
        if any(o.id!=except_id and o.label.casefold()==name.casefold() for o in self.objects):
            raise Refused('duplicate name')

    def add(self,kind,label,**kw):
        if kind!='edge' or label:
            self.check_name(label)
        key='obj'+str(self.serial+1)
        return Scene((*self.objects,Item(key,kind,label,**kw)),self.revision+1,self.serial+1),key

    def changed(self,item):
        objects=tuple(item if o.id==item.id else o for o in self.objects)
        if objects==self.objects:
            raise Refused('already set')
        return replace(self,objects=objects,revision=self.revision+1),item.id

    def edit(self,op,args):
        if op=='node':
            return self.add('node',args['name'])
        if op=='arrow':
            a=self.get(args['from'],'node')
            b=self.get(args['to'],'node')
            if a==b:
                raise Refused('need distinct ends')
            return self.add('edge','',start=a.id,end=b.id)
        if op=='redirect':
            edge=self.get(args['edge'],'edge')
            end=self.get(args['to'],'node')
            if end.id==edge.start:
                raise Refused('target equals source')
            return self.changed(replace(edge,end=end.id))
        if op=='group':
            ids=tuple(args['members'])
            if len(ids)<2 or len(set(ids))!=len(ids):
                raise Refused('group needs distinct members')
            for key in ids:
                self.get(key,'node')
            if any(set(ids).intersection(o.members) for o in self.objects):
                raise Refused('node already grouped')
            return self.add('group',args['name'],members=tuple(sorted(ids)))
        item=self.get(args['target'])
        if op=='remove' or op=='ungroup':
            if op=='ungroup' and item.kind!='group':
                raise Refused('group required')
            if any(item.id in o.members or item.id==o.start or item.id==o.end for o in self.objects):
                raise Refused('referenced object')
            return replace(self,objects=tuple(o for o in self.objects if o!=item),revision=self.revision+1),item.id
        if op=='move':
            seq=list(self.objects)
            if args['position'] not in CAT['position'] or item.kind!='node':
                raise Refused('invalid move')
            ids=[j for j,o in enumerate(seq) if o.kind=='node']
            i=ids.index(seq.index(item))
            j=i+int(CAT['position'][args['position']])
            if not 0<=j<len(ids):
                raise Refused('outside ordering')
            a,b=ids[i],ids[j]
            seq[a],seq[b]=seq[b],seq[a]
            return replace(self,objects=tuple(seq),revision=self.revision+1),item.id
        if op=='rename':
            self.check_name(args['name'],item.id)
            return self.changed(replace(item,label=args['name']))
        if op=='set':
            k,v=args['property'],args['value']
            if k=='label':
                self.check_name(v,item.id)
            elif k not in CAT['property'] or v not in CAT['colour' if k=='background' else k]:
                raise Refused('invalid property')
            elif (k=='style' and item.kind!='edge') or (k=='shape' and item.kind!='node'):
                raise Refused('incompatible style')
            elif item.kind=='edge' and k!='style' and k!='colour':
                raise Refused('unsupported edge attribute')
            elif k=='size' and item.kind!='node':
                raise Refused('unsupported size')
            return self.changed(replace(item,**{k:v}))
        raise Refused('unknown edit')
