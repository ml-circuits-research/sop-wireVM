"""Compare decoded SOP and text with Python on fixed held-out rVSS inputs."""
import json,os,sys,subprocess
from pathlib import Path
from hashlib import sha256
import torch
from wirevm.converse import Chat

root=Path(__file__).resolve().parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
sys.path[:0]=[str(root.parent/'experiments'/s) for s in ('e19_circuits','e17_review')]
import evaluate as circuit
from panels import inputs


@torch.inference_mode()
def reference(k,path,items):
    if k=='circuitVSS':
        cfg,_=circuit.archive.unpack(path)
        net=circuit.load(path)
        enc=circuit.ReplyFields(8192,circuit.reading.declared_schema())
        decoder=circuit.ReplyDecoder(enc,cfg['vocab'])
        nl=circuit.decode_nl.load(base/'models/e18/wave-22/brief/decodeNL.zip')
        return circuit.dialogue(net,enc,decoder,nl,items)
    bot=Chat(path)
    out=[]
    for x in items:
        if x['turn']=='1':bot.reset()
        user=dict(role='user',circuits=x['input'],texts=[x['user']])
        r=bot.respond(user)
        out.append(dict(output=r['circuits'],text=r['text']))
        assert len(bot.points)<=88
    return out


def check(folder):
    spec=json.loads((folder/'release.json').read_text())
    items=[r for r in inputs('short') if r['turn']=='1'][:12]
    items+=inputs('long')[:3]
    assert items[-3]['turn']=='1'
    output={}
    epoch=spec.get('epoch')
    for mode,meta in spec['models'].items():
        if epoch:
            path=base/'models/e29'/meta['model']/str(epoch)/('circuit.zip' if mode=='circuitVSS' else 'chat.zip')
            assert sha256(path.read_bytes()).hexdigest()==meta['source']
        elif mode=='circuitVSS':path=folder/'circuit.zip'
        else:path=base/'e28/paired'/(('wire' if mode=='wireVSS' else 'point')+'-wave-22')/'chat.zip'
        expected=reference(mode,path,items)
        portable=folder/meta['name']
        assert sha256(portable.read_bytes()).hexdigest()==meta['sha256']
        payload=json.dumps([dict(input=i['input'],reset=i['turn']=='1') for i in items])
        raw=subprocess.check_output(['node',str(root/'parity.mjs'),str(portable)],input=payload.encode())
        actual=json.loads(raw)
        changed=[]
        for j,(a,b) in enumerate(zip(expected,actual['replies'],strict=True)):
            if a['output']!=b['output'] or a['text']!=b['text']:
                print(mode,j,repr(a["text"]),repr(b["text"]),a["output"]==b["output"],flush=True)
                changed.append(j)
        output[mode]=dict(sha256=meta['sha256'],items=len(items),different=changed,
                          empty=sum(not x['text'] for x in expected),wasm_bytes=actual['memory'])
        print(mode,output[mode],flush=True)
    (folder/'parity.json').write_text(json.dumps(output,indent=2)+'\n')
    assert not any(m['different'] for m in output.values())


if __name__=='__main__':
    torch.set_num_threads(1)
    assert not torch.cuda.is_available()
    check(Path(sys.argv[1]))
