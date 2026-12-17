"""Where did the first wrong decision occur on the development batch?"""
import sys
from collections import Counter
from train import arrays,Comparison,DEST,EditorPolicy,torch
from safetensors import safe_open
import json

@torch.inference_mode()
def check(arm,mode):
    path=DEST/arm/(mode+'.safetensors')
    with safe_open(path,framework='pt') as f:
        epoch=int(f.metadata()['epoch'])
        weights={k:f.get_tensor(k) for k in f.keys()}
    c,raw=arrays(arm,'wire')
    m=EditorPolicy(mode,catalog=c)
    m.load_state_dict(weights)
    m.cuda().eval()
    data=Comparison(c,raw)
    errors=Counter()
    by_tool=Counter()
    slots=Counter()
    for batch in data.order(True,0):
        encoding,ids,types,rows,t=data.batch(batch)
        with torch.autocast('cuda',dtype=torch.bfloat16):
            table=m.embed(*encoding)
            actions,score=m(table,ids,types,rows,t[:,1],t[:,2])
        seen=set()
        for i,want,got,args,values in zip(rows.tolist(),t[:,2].tolist(),actions.argmax(-1).tolist(),
                                        t[:,3:].tolist(),score.argmax(-1).tolist(),strict=True):
            if i in seen:continue
            if want!=got:
                errors['stop' if not want or not got else 'tool']+=1
                by_tool[(c['ops'][want] or 'stop')+' -> '+(c['ops'][got] or 'stop')]+=1
            else:
                fail=next((j for j,v in enumerate(args) if v>=0 and v!=values[j]),None)
                if fail is None:continue
                errors['argument']+=1
                slots[c['ops'][want]+'.'+c['slots'][want][fail]]+=1
            seen.add(i)
        errors['ok']+=len(batch)-len(seen)
    stats=json.loads((DEST/arm/(mode+'-fit.json')).read_text())[epoch-1]['dev']
    assert errors['ok']==stats['teacher_forced_exact'] and sum(errors.values())==stats['turns']
    print(json.dumps(dict(arm=arm,mode=mode,epoch=epoch,counts=errors,arguments=slots.most_common(8),tools=by_tool.most_common(8)),indent=2))

if __name__=='__main__':check(*sys.argv[1:])
