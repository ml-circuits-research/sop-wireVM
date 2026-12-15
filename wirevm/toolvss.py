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
        self.renderer()
        return self._realize(text,default)

    def renderer(self):
        if self.net is None:
            from .decode_nl import load
            self.net=load(io.BytesIO(self.decoder))
        return self.net

    def _realize(self,text,default):
        sop=self.reader.read([text])[0]
        if sop:
            raw=self.net.decode(sop)[0]
            result=raw if text.endswith('?') else dialogue.assertion(raw)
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
            if meta.get('strategy')!=self.strategy or meta.get('format') not in (1,2,3):
                raise ValueError('incompatible toolVSS checkpoint')
            files={name:src.read(name) for name in meta['sha256']}
            if any(hashlib.sha256(data).hexdigest()!=meta['sha256'][k] for k,data in files.items()):
                raise ValueError('checksum mismatch')
        if files['lexicon.csv']!=(dialogue.ROOT/'worlds/dialogue/lexicon.csv').read_bytes():
            raise ValueError('incompatible dialogue lexicon')
        self.model=Model.load(io.BytesIO(files['step.npz']))
        self.machine=toolvss.ToolVM
        menu=toolvss.NAMES
        if meta['format']>=2:
            from .tools import conversation
            self.machine=conversation.ConversationVM
            menu=conversation.NAMES
            for name,digest in meta['dependencies'].items():
                if hashlib.sha256((dialogue.ROOT/name).read_bytes()).hexdigest()!=digest:
                    raise ValueError(f'changed dependency {name}')
        if self.model.menu_names()!=menu:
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
        self.keep_unanswered=meta["format"]>=2
        self.policy=None
        if meta['format']==3:
            import numpy as np
            from .tools import chat
            self.machine=chat.ChatVM
            chat.install(self.kb,files['bank.csv'])
            with np.load(io.BytesIO(files['acts.npz']),allow_pickle=False) as policy:
                self.policy=dict(policy)
            if 'issue_features' in self.policy:
                from .tools import open_turn
                self.kb['choice_resolver']=open_turn.Resolver(self.policy)
                self.kb['require_available']=bool(self.policy.get('issue_require_available',False))
            if 'persona_vocabulary' in self.policy:
                self.kb['persona_verifier']={k:v for k,v in self.policy.items() if k.startswith('persona_')}
            if 'source_words' in self.policy:
                from .tools.source_match import Support,GroundedSupport
                scorer=GroundedSupport if 'source_projection' in self.policy else Support
                self.kb['source_matcher']=scorer(self.policy)
            if 'event_questions.json' in files:
                questions=json.loads(files['event_questions.json'])
                self.kb['event_questions']=questions
                for text,form in questions['forms'].items():
                    self.surfaces.setdefault(text,dict(output=text,sop=form['sop']))
            if 'followups.json' in files:
                self.kb['followups']=json.loads(files['followups.json'])
            if 'affect_words' in self.policy:
                self.policy['affect_map']={str(w):(str(label),values.tolist()) for w,label,values in zip(
                    self.policy['affect_words'],self.policy['affect_sign'],self.policy['affect_counts'],strict=True)}
            if 'tone_words' in self.policy:
                self.policy['tone_map']={str(w):(str(label),counts.tolist(),int(rating)/10)
                    for w,label,counts,rating in zip(self.policy['tone_words'],self.policy['tone_sign'],
                        self.policy['tone_counts'],self.policy['tone_rating'],strict=True)}
            if 'context_words' in self.policy:
                self.policy['context_map']={str(w):float(score) for w,score in zip(
                    self.policy['context_words'],self.policy['context_strength'],strict=True)}
        self.explain=False
        self.reset()

    def reset(self):
        self.history={}
        self.previous=[]
        self.entries={}
        if 'choice_resolver' in self.kb:
            self.kb['snapshot']=0
        self.kb['catalog']={}
        self.kb['rules']=[]
        self.index=0
        self.calls=[]
        self.evidence=None
        self.explanation={}

    def attach_results(self,catalog,visible):
        """Attach a read-only snapshot. Only public visible fields are available before lookup."""
        rows={k:dict(v) for k,v in catalog.items()}
        if not all(k.startswith('k.') and all(isinstance(v.get(field),str) for field in ('name','address','city'))
                   for k,v in rows.items()):
            raise ValueError('expected k.* identifiers, names, addresses and cities')
        self.entries=toolvss.attach(rows,visible)
        if 'choice_resolver' in self.kb:
            self.kb['snapshot']+=1
        self.kb['catalog']=rows

    def respond(self,user,limit=72,sentences=4):
        if user.get('role','user')!='user':
            raise ValueError('only user turns can be submitted')
        if self.policy is not None and (limit<4 or sentences<1):
            raise ValueError('toolVSS dialogue needs at least four calls and one sentence')
        if not user['circuits'] or not all(user['circuits']):
            if self.policy is not None:
                from .tools import chat
                return chat.unread(self)
            raise ValueError('input has no complete reading')
        self.calls=[]
        self.evidence=None
        self.explanation={}
        wires={}
        for i,sop in enumerate(user['circuits']):
            VM(ctxt=wires,name=f's{i}').remember(sop)
        current=serialize(list(wires.values()))
        vm=toolvss.begin(self.kb,current,self.index,self.history,self.entries,self.previous,machine=self.machine)
        before=vm.fork() if self.explain else None
        if self.policy is not None:
            from .tools import chat
            vm=chat.run(self,vm,min(8,limit),sentences)
            if not vm.halted:
                return chat.unread(self)
            self.kb['rules']=vm.proof['rules']
        else:
            self.model.solve(vm,max_steps=min(8,limit))
        self.calls=list(vm.trace)
        self.explanation={k:vm.proof[k] for k in ('affect','reasoning','source','act','anchor','rules','ranking','refused','lookup','appraisal','intent','intent_support','followup','filled','elicitation','reaction','binding_check','persona_check','inspection') if k in vm.proof}
        if self.explain:
            if self.policy is None:
                self.explanation['decisions']=self._audit(before)
            self.explanation['executed']=[str(w) for w in self.calls]
        if not vm.halted or sentences<1:
            # The user really spoke, even if all attempted assistant actions failed.
            # Commit only the untouched input. No partial tool result or invented reply.
            if self.keep_unanswered:
                for wire in dialogue.turn(current,self.index,'user'):
                    self.history[wire.id]=wire
                self.previous=[current,None]
                self.index+=2
            return dict(text='',circuits=[],sentences=[],status='abstained',wires=0,drift=0)
        key=next(w.get('text') for w in vm.wmem.values() if w.type=='dialog.ready')
        text=self.surfaces[key]['output']
        output=dialogue.commit(vm,self.history)
        self.previous=[current,output]
        self.index+=2
        self.evidence=vm.proof.get('source') or next((w.get('origin') for w in vm.wmem.values() if w.type=='dialog.row'),None)
        if self.policy is not None and len(self.surfaces[key].get('sentences',()))>1:
            from .textdata import sentences as split_text
            return dict(text=text,circuits=self.surfaces[key]['sentences'],sentences=split_text(text),
                        status='complete',wires=len(parse(output)),drift=0)
        return dict(text=text,circuits=[output],sentences=[text],status='complete',wires=len(parse(output)),drift=0)

    def _audit(self,vm):
        """Re-score successful actions before execution, without altering session state."""
        decisions=[]
        for call in self.calls:
            menu,points=self.model.choices(vm)
            if len(menu)>1:
                top=sorted(range(len(menu)),key=lambda i:-float(points[i]))[:3]
                if menu[top[0]]!=(call.type,dict(call.refs())):
                    raise RuntimeError('audit disagreed with the executed choice')
                choices=[]
                for i in top:
                    name,args=menu[i]
                    row=dict(action=name,references=args,probability=round(float(points[i]),6))
                    wire=vm.wmem.get(args.get('source'))
                    if wire and wire.type in ('dialog.intent','dialog.topic','dialog.finding'):
                        row['argument']=str(wire)
                    choices.append(row)
                decisions.append(dict(call=call.id,legal=len(menu),top=choices))
            vm.step(vm.call(call.type,**dict(call.refs())))
        return decisions
