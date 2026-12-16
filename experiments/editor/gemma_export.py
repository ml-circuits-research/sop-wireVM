"""Export the best adapted FunctionGemma weights as one standard, reconstructible GGUF."""
import shutil,subprocess,sys
from safetensors.torch import save_file
from gemma_data import foundation
from distribute import archive,load_weights,WORK,os,Path,sha256,json,load_file,fingerprint

NOTICE=Path('models/editor/toolLLM')
TOOLKIT=Path(os.getenv('LLAMA_CPP','../local-llm/llama.cpp')).resolve()
LABEL='toolLLM - Modified FunctionGemma 270M - SOP WireVM editor-v1 fine-tune'

def convert():
    source=foundation()
    assert sha256((source/'model.safetensors').read_bytes()).hexdigest()=='af4f8a7c4c5eb82291759fd828720c7bcfcb92a5274556d13dde3caccf5f427b'
    path=WORK/'functiongemma-editor'
    path.mkdir(exist_ok=True)
    weights=load_file(source/'model.safetensors')
    tuned=load_weights('gemma')
    assert set(weights)-set(tuned)=={'model.embed_tokens.weight'} and not set(tuned)-set(weights)
    assert sum(p.numel() for p in tuned.values())==100326016
    weights.update(tuned)
    save_file(weights,path/'model.safetensors',metadata={'format':'pt','modifications':LABEL})
    for f in ('config.json','tokenizer.model','generation_config.json','special_tokens_map.json',
              'tokenizer_config.json','added_tokens.json'):
        shutil.copyfile(source/f,path/f)
    for f in NOTICE.glob('*.txt'):
        shutil.copyfile(f,path/f.name)
    out=WORK/'assistant-f16.gguf'
    subprocess.run([sys.executable,TOOLKIT/'convert_hf_to_gguf.py',path,'--model-name',LABEL,
                    '--outfile',out,'--outtype','f16'],check=True)
    return out

def quantize(out,kind):
    path=WORK/('assistant-'+kind+'.gguf')
    subprocess.run([TOOLKIT/'build/bin/llama-quantize','--pure',out,path,kind,'4'],check=True)
    return path

def package(model):
    dest=WORK/'distribution'/model.stem
    dest.mkdir(parents=True,exist_ok=True)
    info=dict(name=LABEL,dataset=fingerprint(),gguf=model.name,bytes=model.stat().st_size,
              sha256=sha256(model.read_bytes()).hexdigest(),parts=[])
    notices={k.name:k.read_bytes() for k in sorted(NOTICE.glob('*.txt'))}
    assert len(notices)==3
    with model.open('rb') as f:
        while data:=f.read(48*1024*1024):
            name=f'toolLLM-{len(info["parts"])+1:02}.zip'
            archive(dest/name,{**notices,'modified.gguf.part':data})
            info['parts'].append(dict(name=name,sha256=sha256((dest/name).read_bytes()).hexdigest(),
                                      bytes=(dest/name).stat().st_size))
    (dest/'model.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)

if __name__=='__main__':
    out=convert()
    for q in sys.argv[1:] or ['Q5_0']:
        package(quantize(out,q))
