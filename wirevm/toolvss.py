"""toolVSS implements the same session boundary as wirevm.converse.Chat."""
import csv
import hashlib
import io
import json
import zipfile

from . import Refused, VM, reading, serialize, parse
from .corpus import multiline
from .model import Model
from .tools import dialogue,toolvss


class Surfaces(dict):
    """Only checked SOP readings reach the renderer. An uncached literal must survive decode and re-read."""
    def __init__(self, decoder, reader):
        super().__init__()
        self.decoder=decoder
        self.reader=reader
        self.net=None

    def get(self,text,default=None):
        if text in self:
            return self[text]
        if self.net is None:
            from .decode_nl import load
            self.net=load(io.BytesIO(self.decoder))
        sop=self.reader.read([text])[0]
        if sop:
            result=dialogue.assertion(self.net.decode(sop)[0])
            if result==text and self.reader.read([result])[0]==sop:
                self[text]=dict(sop=sop,output=result)
                return self[text]
        return default


class ToolChat:
    strategy='toolVSS'

    def __init__(self,folder=None,reader=None):
        self.reader=reader or reading.Readings('rvss')
        with zipfile.ZipFile(folder or dialogue.ROOT/'models/toolVSS.zip') as src:
            meta=json.loads(src.read('manifest.json'))
            if meta.get('strategy')!=self.strategy or meta.get('format')!=1:
                raise ValueError('incompatible toolVSS checkpoint')
            files={name:src.read(name) for name in meta['sha256']}
            if any(hashlib.sha256(data).hexdigest()!=meta['sha256'][k] for k,data in files.items()):
                raise ValueError('checksum mismatch')
        if files['lexicon.csv']!=(dialogue.ROOT/'worlds/dialogue/lexicon.csv').read_bytes():
            raise ValueError('incompatible dialogue lexicon')
        self.model=Model.load(io.BytesIO(files['step.npz']))
        if self.model.menu_names()!=toolvss.NAMES:
            raise ValueError('incompatible menu')
        self.surfaces=Surfaces(files['decodeNL.zip'],self.reader)
        groups={}
        for row in csv.DictReader(files['certified.csv'].decode().splitlines()):
            key=row['input']
            self.surfaces[key]=dict(sop=multiline(row['sop']),output=row['output'])
            if row['group']!='value':
                groups.setdefault(row['group'],[]).append(key)
        question=files['clarify.txt'].decode()
        self.surfaces[question]=dict(sop=files['clarify.sop'].decode(),output=question)
        self.kb=dict(phrases=groups,options=[(k,t) for k,ts in groups.items() for t in ts],
                     certified=self.surfaces,fields=['address','city'],clarify=question)
        self.reset()

    def reset(self):
        self.history={}
        self.previous=[]
        self.entries={}
        self.kb['catalog']={}
        self.index=0
        self.calls=[]
        self.evidence=None

    def attach_results(self,catalog,visible):
        """Attach a read-only snapshot. Only public visible fields are available before lookup."""
        rows={k:dict(v) for k,v in catalog.items()}
        if not all(k.startswith('k.') and all(isinstance(v.get(field),str) for field in ('name','address','city'))
                   for k,v in rows.items()):
            raise ValueError('expected k.* identifiers, names, addresses and cities')
        self.entries=toolvss.attach(rows,visible)
        self.kb['catalog']=rows

    def respond(self,user,limit=72,sentences=4):
        if not user['circuits'] or not all(user['circuits']):
            raise ValueError('input has no complete reading')
        if user.get('role','user')!='user':
            raise ValueError('only user turns can be submitted')
        self.calls=[]
        self.evidence=None
        wires={}
        for i,sop in enumerate(user['circuits']):
            VM(ctxt=wires,name=f's{i}').remember(sop)
        current=serialize(list(wires.values()))
        vm=toolvss.begin(self.kb,current,self.index,self.history,self.entries,self.previous)
        self.model.solve(vm,max_steps=min(8,limit))
        self.calls=list(vm.trace)
        if not vm.halted or sentences<1:
            return dict(text='',circuits=[],sentences=[],status='abstained',wires=0,drift=0)
        key=next(w.get('text') for w in vm.wmem.values() if w.type=='dialog.ready')
        text=self.surfaces[key]['output']
        output=dialogue.commit(vm,self.history)
        self.previous=[current,output]
        self.index+=2
        self.evidence=vm.proof.get('source') or next((w.get('origin') for w in vm.wmem.values() if w.type=='dialog.row'),None)
        return dict(text=text,circuits=[output],sentences=[text],status='complete',wires=len(parse(output)),drift=0)
