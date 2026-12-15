"""Validate syntax, decodeNL text and strict syntactic round-trip for every eligible output."""
import subprocess,os,hashlib,json,sys
from spec import phrases,values,root,base
from wirevm import decode_nl,reading

def certify(texts):
    reader=reading.Readings('rvss')
    sops=reader.read(texts,jobs=4,chunk=150)
    path=base.parent/'models/e29/wire12/8/decodeNL.zip'
    decoder=decode_nl.load(path)
    outputs=[decoder.decode(s)[0] if s else '' for s in sops]
    # A single value is an assertion. Constrain only its final punctuation.
    from wirevm.tools.dialogue import assertion
    value_forms={v+'.' for vs in values.values() for v in vs}
    outputs=[assertion(o) if t in value_forms else o for t,o in zip(texts,outputs)]
    back=reader.read(outputs,jobs=3)
    allowed={t:dict(sop=s,output=o) for t,s,o,r in zip(texts,sops,outputs,back) if s and s==r}
    records=''.join(json.dumps(['out',row['output'],row['sop']])+'\n' for row in allowed.values())
    proc=subprocess.run(['node','experiments/e9_text/validate.mjs'],input=records,text=True,capture_output=True,check=True)
    report=dict(reader=reader.cache_key,decoder_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                candidates=len(texts),reread_exact=len(allowed),native=json.loads(proc.stdout))
    print(report,flush=True)
    print('excluded',[(t,o) for t,o in zip(texts,outputs) if t not in allowed][:18])
    print('variants',[(t,o) for t,o in zip(texts,outputs) if t!=o and t in allowed][:18])
    (root/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    (base/'certified.json').write_text(json.dumps(allowed))

if __name__=='__main__':
    texts={v+'.' for vs in values.values() for v in vs}
    texts.update(t for group in phrases().values() for t in group)
    certify(sorted(texts))
