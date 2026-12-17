"""Deterministic browser distributions. One small common catalog and row-scaled signed matrices."""
import sys,zipfile
from play import *
from wirevm.tools.runtime import _catalog

def packed(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()

def specification_for_js():
    return dict(_catalog(),dataset=fingerprint())

def archive(dest,files):
    with zipfile.ZipFile(dest,'w') as f:
        for name,content in files.items():
            f.writestr(zipfile.ZipInfo(name),content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(dest,dest.stat().st_size,sha256(dest.read_bytes()).hexdigest(),flush=True)

def quantize(mode):
    return pack_wire(mode,load_weights(mode),specification_for_js())


def pack_wire(mode,weights,config):
    stride=max(map(len,config['slots']))
    if len(weights['role.weight'])!=len(config['ops'])*stride:
        raise ValueError('Argument table differs from exported menu')
    body=bytearray()
    info={}
    restored={}
    for key,param in weights.items():
        x=param.float().numpy()
        info[key]=dict(offset=len(body),shape=x.shape)
        if len(x.shape)==1:
            body.extend(x.astype('<f4').tobytes())
            restored[key]=param
        else:
            scale=np.maximum(abs(x).max(axis=1,keepdims=True),1e-12)/127
            q=np.rint(x/scale).clip(-127,127).astype('i1')
            body.extend(scale.astype('<f4').tobytes())
            body.extend(q.tobytes())
            restored[key]=torch.from_numpy(q*scale)
        assert len(body)%4==0
    files={'manifest.json':packed(dict(mode=mode,dataset=config['dataset'],tensors=info)),'weights':body}
    return files,restored

if __name__=='__main__':
    dest=WORK/'dist' if V2 else Path('models/editor')
    dest.mkdir(exist_ok=True)
    for mode in sys.argv[1:]:
        if mode=='catalog':
            archive(dest/'catalog.zip',{'catalog.json':packed(specification_for_js())})
        else:
            files,restored=quantize(mode)
            archive(dest/(mode+'.zip'),files)
            if os.environ.get('MEASURE_INT8'):
                from compare import evaluate
                evaluate(mode+'-int8',Wires(mode,weights=restored),'dev',96)
