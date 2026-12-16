"""Experimental, explicit document mode. Only a verified quotation can be spoken.

The model can propose any span. The original text owns the answer. The lookup
and its temporary source matcher belong to one execution, never to a user's
profile or to the shared chat policy.
"""
import hashlib
import torch
from .. import Refused
from . import dialogue_space as space
from . import chat,dialogue,toolvss
from .evidence_map import best_span


class _Citation:
    def __init__(self,index,document,source,start,end):
        if not 0<=start<end<=len(document):
            raise ValueError('invalid citation')
        self.index=index
        self.value=document[start:end]
        self.evidence=dict(sha256=source,start=start,end=end)

    def consult(self,wires,turn,timeline):
        if turn.get('speaker')!='user' or int(turn.get('index'))!=self.index:
            return None
        ev=self.evidence
        return dict(owner='document',field='quotation',value=self.value,status='found',
                    turn=ev['sha256'],clause=f"{ev['start']}-{ev['end']}")


class DocumentSession:
    """One fixed source, a causal sequence of user queries, and an isolated execution history."""
    def __init__(self,bot,model,document):
        if model.training:
            raise ValueError('model must be in evaluation mode')
        self.model=model
        self.device=next(model.parameters()).device
        self.bot=bot
        self.document=document
        self.source=hashlib.sha256(document.encode()).hexdigest()
        self.vocab={}
        self.questions=[]
        self.history={}
        self.calls=[]
        self.index=0
        parts=list(space.sentences(document))
        circuits=bot.reader.read(parts)
        offset=0
        observations=[]
        for part,sop in zip(parts,circuits,strict=True):
            offset=document.index(part,offset)
            observations.append((offset,part,sop))
            offset+=len(part)
        doc,self.spans=space.encode(observations,self.vocab)
        if not len(doc):
            raise ValueError('no evidence locations')
        self.memory=torch.as_tensor(doc[None],device=self.device)

    @torch.inference_mode()
    def ask(self,question):
        """The caller explicitly selects document lookup. Abstention carries no assertion."""
        self.calls=[]
        sop,=self.bot.reader.read([question])
        row,_=space.encode([(0,question,sop)],self.vocab)
        self.questions.append(torch.as_tensor(row,device=self.device))
        index=self.index
        self.index+=2

        def abstain(reason):
            if sop:
                for w in dialogue.turn(sop,index,'user'):
                    self.history[w.id]=w
            return dict(status='abstained',reason=reason,text='',circuits=[],source=None)

        if not sop or not len(row):
            return abstain('unread')
        q=torch.nn.utils.rnn.pad_sequence(self.questions,batch_first=True)
        action,bounds,_=self.model(self.memory,q[None],True,True)
        if action[0,-1].argmax().item()!=0:
            return abstain('no quotation')
        a,b=best_span(bounds[0,-1])
        literal,(lo,hi)=space.quote(self.document,self.spans,int(a),int(b))
        source=_Citation(index,self.document,self.source,lo,hi)
        text=dialogue.assertion(literal)
        # Even a previously cached phrase must pass the same current round trip.
        surfaces=self.bot.surfaces
        surfaces.renderer()
        valid=surfaces._realize(text,None)
        if not valid or valid['output']!=text:
            return abstain('uncertified')
        kb=dict(self.bot.kb,source_matcher=source)
        vm=toolvss.begin(kb,sop,index,history=self.history,machine=chat.ChatVM)
        try:
            chat.recall(vm)
        except Refused:
            return abstain('refused')
        if vm.proof['lookup']['value']!=literal or vm.proof['source'][:2]!=(self.source,f'{lo}-{hi}'):
            raise ValueError('inconsistent citation')
        output=dialogue.commit(vm,self.history)
        self.calls=list(vm.trace)
        return dict(status='complete',text=text,circuits=[output],source=dict(source.evidence))
