"""Export the best adapted FunctionGemma weights as one standard, reconstructible GGUF."""
import shutil,subprocess,sys
from safetensors.torch import save_file
from gemma_data import foundation
from circuits.lineage import packaged
from traces import LIMITS
from distribute import specification_for_js,archive,load_weights,WORK,os,Path,sha256,json,load_file,fingerprint

NOTICE=Path('models/editor/toolLLM')
TOOLKIT=Path(os.getenv('LLAMA_CPP','../local-llm/llama.cpp')).resolve()
EDITION='editor-'+WORK.name
LABEL=f'toolLLM - Modified FunctionGemma 270M - SOP WireVM {EDITION} fine-tune'

def notices():
    files={p.name:p.read_bytes() for p in sorted(NOTICE.glob('*.txt'))}
    assert set(files)=={'Notice.txt','Terms.txt','Prohibited-Use.txt'}
    files['Notice.txt']=files['Notice.txt'].replace(b'editor-v1',EDITION.encode())
    assert EDITION.encode() in files['Notice.txt']
    return files

def convert(*,folder=WORK,label=LABEL):
    source=foundation()
    assert sha256((source/'model.safetensors').read_bytes()).hexdigest()=='af4f8a7c4c5eb82291759fd828720c7bcfcb92a5274556d13dde3caccf5f427b'
    path=folder/'functiongemma-editor'
    path.mkdir(exist_ok=True)
    weights=load_file(source/'model.safetensors')
    tuned=load_weights('gemma') if folder==WORK else load_file(folder/'gemma.safetensors')
    assert set(weights)-set(tuned)=={'model.embed_tokens.weight'} and not set(tuned)-set(weights)
    assert sum(p.numel() for p in tuned.values())==100326016
    weights.update(tuned)
    save_file(weights,path/'model.safetensors',metadata={'format':'pt','modifications':label})
    for f in ('config.json','tokenizer.model','generation_config.json','special_tokens_map.json',
              'tokenizer_config.json','added_tokens.json'):
        shutil.copyfile(source/f,path/f)
    for name,body in notices().items():
        (path/name).write_bytes(body)
    out=folder/'assistant-f16.gguf'
    subprocess.run([sys.executable,TOOLKIT/'convert_hf_to_gguf.py',path,'--model-name',label,
                    '--outfile',out,'--outtype','f16'],check=True)
    return out

def quantize(out,kind):
    path=out.parent/('assistant-'+kind+'.gguf')
    subprocess.run([TOOLKIT/'build/bin/llama-quantize','--pure',out,path,kind,'4'],check=True)
    return path

def action_contract(menu):
    return {op:keys for op,keys in zip(menu['ops'],menu['slots'],strict=True) if op}


def package(model):
    dest=WORK/'distribution'/model.stem
    dest.mkdir(parents=True,exist_ok=True)
    info=dict(name=LABEL,lineage=packaged("toolLLM"),limits=LIMITS,dataset=fingerprint(),gguf=model.name,bytes=model.stat().st_size,
              sha256=sha256(model.read_bytes()).hexdigest(),parts=[])
    menu=specification_for_js()
    info['arguments']=action_contract(menu)
    documents=notices()
    with model.open('rb') as f:
        while data:=f.read(48*1024*1024):
            name=f'toolLLM-{len(info["parts"])+1:02}.zip'
            archive(dest/name,{**documents,'modified.gguf.part':data})
            info['parts'].append(dict(name=name,sha256=sha256((dest/name).read_bytes()).hexdigest(),
                                      bytes=(dest/name).stat().st_size))
    (dest/'model.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)

if __name__=='__main__':
    out=convert()
    for q in sys.argv[1:] or ['Q5_0']:
        package(quantize(out,q))
