"""Export only the selected checkpoints to a separate static preview directory."""
from pathlib import Path
import hashlib,json,os,sys,shutil,subprocess
from safetensors.torch import load_file
from train import released,source,details,sha,DEST,HERE,SMALL,ARMS
from distribute import pack_wire,archive
from wirevm.tools.editor_limits import LIMITS
import gemma_export as ge

ROOT=HERE.parents[1]
OUT=DEST/'preview'

def copy(src,dst):
    target=OUT/dst
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,target)

def assets():
    OUT.mkdir(exist_ok=True)
    for pattern in ['browser/*.mjs','browser/drawing-hashes.LICENSE',
            'sopworld/src/parser.mjs','experiments/schema_tools/frames.mjs']:
        for p in ROOT.glob(pattern):copy(p,p.relative_to(ROOT))
    copy(ROOT/'browser/kernels.wasm','build/kernels.wasm')
    for name in ['inference.mjs','restore-menu.mjs']:
        copy(HERE/name,'experiments/compare/'+name)
    for p in (HERE/'ui').iterdir():copy(p,p.name)
    for name in ('engine.mjs','single.mjs','transport.mjs'):
        copy(HERE.parent/'api'/name,'experiments/api/'+name)
    for name in ['soplang-nlu.mjs','soplang-nlu-assets.zip','rvss.zip']:
        copy(ROOT/'demo/dist/build/nlu'/name,'build/nlu/'+name)
    for name in ['function-gemma.mjs','feedback.mjs','transcript.mjs']:
        copy(ROOT/'demo/ui'/name,name)
    for p in (ROOT/'demo/vendor/gemma').iterdir():copy(p,'build/gemma/'+p.name)
    copy(ROOT/'../soplang-nlu/LICENSE','build/nlu/LICENSE')
    copy(ROOT/'../soplang-nlu/strategies/z3/src/lattice/morph.mjs','build/nlu/morph.mjs')
    sql=ROOT/'node_modules/sql.js'
    copy(sql/'LICENSE','build/sql/LICENSE')
    copy(sql/'dist/sql-wasm-browser.wasm','build/sql/sql.wasm')
    (OUT/'build/sql/sql.mjs').write_text('let module;\n'+(sql/'dist/sql-wasm-browser.js').read_text()+'\nexport default initSqlJs;\n')
    for p in (ROOT/'runs/knowledge').iterdir():
        if p.is_file():copy(p,'build/knowledge/'+p.name)
    raw=subprocess.check_output(['node','experiments/compare/export-menu.mjs'])
    archive(OUT/'build/runtime.zip',{'menu':raw})
    assert raw==(DEST/'packed.json').read_bytes()

def small(arm,mode):
    best=released(arm,mode)
    info,menu=source(arm)
    files,_=pack_wire(mode,load_file(DEST/arm/(mode+'.safetensors')),dict(menu,dataset=info['menu']))
    archive(OUT/'build'/(arm+'-'+mode+'.zip'),files)
    return best

def language():
    arm=json.loads((DEST/'choice.json').read_text())['winner']
    row=released(arm,'toolLLM')
    info,c=source(arm)
    folder=DEST/arm
    label='toolLLM - Modified FunctionGemma 270M - WireVM comparison'
    f16=ge.convert(folder=folder,label=label)
    model=ge.quantize(f16,'Q5_0')
    attrs=details(arm,'toolLLM',1,row['epoch'])
    meta=dict(name=label,arm=arm,lineage=json.loads(attrs['lineage']),limits=LIMITS,
        arguments=ge.action_contract(c),dataset=info['menu'],gguf=model.name,
        bytes=model.stat().st_size,sha256=sha(model),parts=[])
    docs=ge.notices()
    with model.open('rb') as f:
        while block:=f.read(48*1024*1024):
            name=f'toolLLM-{len(meta["parts"])+1:02}.zip'
            path=OUT/'build/gemma'/name
            archive(path,{**docs,'modified.gguf.part':block})
            meta['parts'].append(dict(name=name,bytes=path.stat().st_size,sha256=sha(path)))
    (OUT/'build/gemma/model.json').write_text(json.dumps(meta,indent=2)+'\n')

def manifest():
    items=[]
    for mode in SMALL:
        for arm in ('typed','plain','baseline'):
            name=arm+'-'+mode
            if not (OUT/'build'/(name+'.zip')).exists():continue
            released(arm,mode)
            info,_=source(arm)
            items.append(dict(name=name,arm=arm,mode=mode,dataset=info['menu']))
    gemma=OUT/'build/gemma/model.json'
    if gemma.exists():
        meta=json.loads(gemma.read_text())
        items.append(dict(name='toolLLM',arm=meta['arm'],mode='toolLLM',dataset=meta['dataset']))
    hashes={p.relative_to(OUT/'build').as_posix():sha(p) for p in sorted((OUT/'build').rglob('*')) if p.is_file()}
    (OUT/'manifest.json').write_text(json.dumps(dict(items=items,files=hashes),indent=2)+'\n')

if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='assets':assets()
        elif arg=='language':language()
        elif arg=='manifest':manifest()
        elif arg in ARMS:
            for mode in SMALL:small(arg,mode)
        else:raise ValueError(arg)
