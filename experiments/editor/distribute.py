"""Deterministic browser distributions. One small common catalog and row-scaled signed matrices."""
import sys,zipfile
from play import *
from wirevm.tools.editor import TYPES,BOOK,DIALOGUE_TOOLS
from wirevm.tools.editor_scene import INK, CAT
from wirevm.tools.editor_policy import CLASSES,BINS,SHAPE_FEATURES
from wirevm.tools.drawing_svg import font

def packed(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()

def specification_for_js():
    # DejaVu Sans advances and kerning for ASCII scene labels. Other labels use canvas when available.
    chars=''.join(chr(c) for c in range(32,127))
    face=font(32)
    widths={c:face.getlength(c) for c in chars}
    kern={}
    for a in chars:
        for b in chars:
            dx=face.getlength(a+b)-widths[a]-widths[b]
            if dx:
                kern[a+b]=dx
    return dict(version=2 if V2 else 1,**({'literalParts':True} if os.environ.get('WIREVM_EDITOR_LITERAL_PARTS')=='1' else {}),
                **({'dialogue':sorted(DIALOGUE_TOOLS)} if DIALOGUE else {}),
                orderedRoles=V2 or os.environ.get('WIREVM_EDITOR_ORDER')=='joint',
                shapeFeatures=sorted(SHAPE_FEATURES),dataset=fingerprint(),public=[vars(w) for w in PUBLIC],
                replies=REPLIES,book=BOOK,cat=CAT,ink=INK,
                bins=BINS,dim=D,classes=CLASSES,ops=OPS,slots=SLOTS,domain=mask(),
                types=[{k:TYPES[op,k] for k in keys} for op,keys in zip(OPS,SLOTS)],
                positions=POSITIONS,limit=LIMIT,widths=widths,kern=kern)

def archive(dest,files):
    with zipfile.ZipFile(dest,'w') as f:
        for name,content in files.items():
            f.writestr(zipfile.ZipInfo(name),content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(dest,dest.stat().st_size,sha256(dest.read_bytes()).hexdigest(),flush=True)

def quantize(mode):
    body=bytearray()
    info={}
    restored={}
    for key,param in load_weights(mode).items():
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
    files={'manifest.json':packed(dict(mode=mode,dataset=fingerprint(),tensors=info)),'weights':body}
    weights=selection_weights(mode)
    if weights:files['order.json']=packed(dict(dataset=fingerprint(),mode=mode,weights=weights))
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
