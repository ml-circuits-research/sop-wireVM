"""Time one request at a time including execution and independent evaluation, without speech/reading."""
from time import perf_counter
import gc
import numpy as np
import torch
from compare import record
from compare_all import MODES
from play import Gemma, Request, Wires
from shared import SPEC, V2, digest, episodes, fingerprint, json, replay, restore


def timed(model, row):
    # Supply the identical initial board and inputs as in the main evaluation.
    initial=restore(row['state'])
    request=Request(initial,row['text'],row['syntax'])
    start=perf_counter()
    prediction,=model.run([request])
    torch.cuda.synchronize()
    predicted=perf_counter()
    expected,_=replay(initial,row)
    record(0,initial,initial,expected,prediction,row)
    end=perf_counter()
    return [(predicted-start)*1000,(end-predicted)*1000,(end-start)*1000]


def benchmark():
    if not V2:
        raise RuntimeError('use WIREVM_EDITOR_VERSION=2')
    def key(row):
        return digest('editor-latency.731.'+row['source']+'/'+row['session'])
    pool=sorted((group[0] for group in episodes(('test',))),key=key)
    warmup=pool[:5]
    sample=pool[5:105]
    assert len(set(map(key,warmup+sample)))==105
    dest=SPEC.parent/'comparison'
    dest.mkdir(exist_ok=True)
    result=dict(manifest=fingerprint(),device=torch.cuda.get_device_name(),batch=1,
                warmup=len(warmup),sample_size=len(sample),sample_digest=digest(''.join(map(key,sample))),
                units='ms',models={})
    for mode in MODES:
        model=Gemma() if mode=='toolLLM' else Wires(mode,'cuda')
        for row in warmup:
            timed(model,row)
        measurements=np.array([timed(model,r) for r in sample])
        result['models'][mode]={
            name:dict(p50=round(float(np.median(v)),3),p95=round(float(np.quantile(v,.95)),3),
                      mean=round(float(np.mean(v)),3))
            for name,v in zip(['model_and_execution','reference_and_check','total'],measurements.T)}
        print(mode,result['models'][mode],flush=True)
        del model
        gc.collect()
        torch.cuda.empty_cache()
    (dest/'latency.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    benchmark()
