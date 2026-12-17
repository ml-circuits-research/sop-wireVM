"""Free-running inference. The only inputs are the request and public state."""
from dataclasses import dataclass
import torch
from safetensors import safe_open
from safetensors.torch import load_file
from bind import atoms, bind, np
from shared import *
from policies import EditorPolicy, POSITIONS
from wirevm.tools.editor_policy import (Representation, type_id, S, OPS, SLOTS,
                                        const_features, D, mask)
from wirevm.sop import SopError

from wirevm.tools.editor_limits import LIMITS
LIMIT=LIMITS['limit']

@dataclass(frozen=True)
class Request:
    session:Session
    text:str
    syntax:str

@dataclass
class Outcome:
    session:Session
    calls:list
    response:str=''
    error:str=''
    raw:str=''
    # Retain the proposed tool identifiers even if the VM refuses an argument.
    attempts:tuple=()
    events:tuple=()

def load_weights(name):
    p=str(WORK/(name+'.safetensors'))
    with safe_open(p,framework='pt') as f:
        assert f.metadata()['dataset']==fingerprint()
    return load_file(p)

def complete(vm,raw=''):
    if not vm.trace:
        raise Refused('empty program')
    calls=vm.trace.copy()
    return Outcome(close(vm),calls,vm.response,raw=raw,events=tuple(vm.events) if DIALOGUE else ())

def verify(request,program):
    vm=request.session.begin(request.syntax)
    try:
        calls=parse(program)
        if not 1<=len(calls)<=LIMIT:
            raise Refused('empty or too long')
        for i,w in enumerate(calls,1):
            if w.type not in OPS or w.id!='t'+str(i):
                raise Refused('invalid tool or call ID')
            vm.step(w)
        return complete(vm,program)
    except (Refused,SopError) as e:
        return Outcome(request.session,vm.trace.copy(),error=str(e),raw=program)

def selection_weights(mode):
    if V2 or os.environ.get('WIREVM_EDITOR_ORDER')=='joint':
        return None
    if os.environ.get('WIREVM_EDITOR_ORDER')=='legacy':
        return {}
    data=json.loads((Path('models/editor')/(mode+'-order.json')).read_text())
    if data['mode']!=mode or data['dataset']!=fingerprint():
        raise ValueError('selection weights incompatible with this model')
    return data['weights']

class Wires:
    def __init__(self,mode,device='cpu',weights=None,correction='auto'):
        self.m=EditorPolicy(mode)
        self.m.load_state_dict(load_weights(mode) if weights is None else weights)
        self.m.to(device).eval()
        self.device=device
        self.basis=atoms()
        self.public=[const_features(w) for w in PUBLIC]
        self.allowed=mask()
        self.correction=selection_weights(mode) if correction=='auto' else correction

    @torch.inference_mode()
    def predict(self,reps,actions=None):
        lens=np.array([len(r.features) for r in reps])
        bank={((0,0,0),):0}
        for features in self.public:
            bank[features]=len(bank)
        ids=np.zeros((len(reps),max(lens)),np.int64)
        kinds=np.zeros((len(reps),S+max(lens)),np.int64)
        kinds[:,:S]=[type_id(w) for w in PUBLIC]
        for i,r in enumerate(reps):
            ids[i,:lens[i]]=[bank.setdefault(f,len(bank)) for f in r.features]
            kinds[i,S:S+lens[i]]=r.types
        count=np.array([len(f) for f in bank])
        start=count.cumsum()-count
        features=np.asarray([v for f in bank for v in f],np.int32)
        if max(count)<=127:
            vectors=bind(self.basis,features,start)
        else:
            vectors=np.add.reduceat(self.basis[features[:,0]]*self.basis[features[:,1]],start,axis=0,dtype=np.int32)
        cols=np.arange(max(count))
        terms=features[np.where(cols<count[:,None],start[:,None]+cols,0),2]
        def gpu(data):
            return torch.as_tensor(data,device=self.device)
        table=self.m.embed(gpu(vectors),gpu(terms).long(),gpu(count))
        ops,slots=self.m(table,gpu(ids),gpu(kinds),gpu(np.arange(len(reps))),gpu(lens-1),
                         None if actions is None else gpu(actions))
        if actions is not None:
            return slots.cpu().numpy()
        if self.correction is not None:
            # Point only to public objects. The operation is already decided.
            chosen=ops.argmax(-1).tolist()
            adjustments=np.zeros(tuple(slots.shape),dtype=np.float32)
            for i,(rep,op) in enumerate(zip(reps,chosen)):
                for col,key in enumerate(SLOTS[op]):
                    weights=self.correction.get(OPS[op]+'/'+key,{})
                    for index,roles in rep.candidates.items():
                        adjustments[i,col,index]=sum(weights.get(k,0.) for k in roles)
            slots+=gpu(adjustments)
        return torch.cat([ops.argmax(-1)[:,None],slots.argmax(-1)],-1).tolist()

    def run(self,requests):
        vms=[r.session.begin(r.syntax) for r in requests]
        reps=[Representation(v.state,v.messages,ordered=self.correction is None) for v in vms]
        out=[None]*len(vms)
        while True:
            todo=[]
            for i,r in enumerate(reps):
                if out[i] is None:
                    if len(r.features)>POSITIONS:
                        out[i]=Outcome(vms[i].before,vms[i].trace,error='context limit')
                    else:
                        todo.append(i)
            if not todo:
                return out
            for i,(op,*indices) in zip(todo,self.predict([reps[j] for j in todo])):
                v,r=vms[i],reps[i]
                candidate=None
                try:
                    if op==0:
                        out[i]=complete(v)
                        continue
                    if len(v.trace)>=LIMIT:
                        raise Refused('call limit')
                    refs={}
                    for j,key in enumerate(SLOTS[op]):
                        k=indices[j]
                        ref=PUBLIC[k].id if k<S else r.handles[k-S]
                        if not ref or not self.allowed[op][j][type_id(r.memory[ref])]:
                            raise Refused('missing typed argument')
                        refs[key]=ref
                    before=len(v.events)
                    candidate=v.call(OPS[op],**refs)
                    v.step(candidate)
                    r.add(v.events[before:])
                except Refused as e:
                    proposals=v.trace if candidate is None or v.trace and v.trace[-1] is candidate else [*v.trace,candidate]
                    attempts=tuple(w.type for w in proposals)
                    if op and candidate is None:
                        attempts+=(OPS[op],)
                    out[i]=Outcome(v.before,v.trace.copy(),error=str(e),raw=single(proposals),attempts=attempts)

class Gemma:
    def __init__(self):
        from gemma_data import tokenizer
        from gemma_fit import foundation_model
        self.codec=tokenizer()
        self.m=foundation_model()
        missing,extra=self.m.load_state_dict(load_weights('gemma'),strict=False)
        assert not extra and set(missing)=={'model.embed_tokens.weight','lm_head.weight'},missing
        self.m.eval()

    @torch.inference_mode()
    def run(self,requests):
        from gemma_data import encode
        seq=[encode(self.codec,r.session,r.text) for r in requests]
        fitting=[i for i,x in enumerate(seq) if len(x)+LIMITS['programTokens']<=LIMITS['languageTokens']]
        if len(fitting)!=len(seq):
            output=[Outcome(r.session,[],error='context limit') for r in requests]
            if fitting:
                for i,value in zip(fitting,self.run([requests[i] for i in fitting])):
                    output[i]=value
            return output
        width=max(map(len,seq))
        x=torch.as_tensor([[0]*(width-len(v))+v for v in seq],device='cuda')
        y=self.m.generate(input_ids=x,attention_mask=(x!=0).long(),max_new_tokens=LIMITS['programTokens'],
                          do_sample=False,eos_token_id=106,pad_token_id=0,use_cache=True,
                          top_p=None,top_k=None,temperature=None)
        result=[]
        for r,tokens in zip(requests,y[:,width:].tolist()):
            if 106 not in tokens:
                result.append(Outcome(r.session,[],error='token limit'))
            else:
                result.append(verify(r,self.codec.decode(tokens[:tokens.index(106)])))
        return result
