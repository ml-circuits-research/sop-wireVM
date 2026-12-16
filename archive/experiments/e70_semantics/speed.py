"""Wall clock of independent batch-one comparisons. No reader, tool execution or disk I/O in timing."""
import hashlib
import json
import os
import platform
from time import perf_counter_ns
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import numpy as np
import onnxruntime
import tokenizers
from encode import ROOT, WORK, MODEL, clinc, Encoder, FILES, REVISION, vectors


def describe(values):
    return dict(n=len(values),mean=float(np.mean(values)),median=float(np.median(values)),
                p95=float(np.percentile(values,95)))


def measure(fn,inputs):
    for x in inputs[:32]:
        fn(x)
    samples = []
    for x in inputs:
        start = perf_counter_ns()
        fn(x)
        samples.append((perf_counter_ns()-start)/1e6)
    return describe(samples)


def main():
    enc = Encoder(MODEL)
    original = vectors('intent')
    data = [t for _,t,_,c in clinc('train') if c]
    prompts = data[:1000]
    assert len(prompts)==1000
    # Also catch runtime differences between offline and interactive encoding.
    max_deviation = max(float(np.max(np.abs(enc(t)-original[t]))) for t in prompts[:32])
    assert max_deviation < 1e-5
    report = dict(revision=REVISION,source='https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2',
                  license='Apache-2.0',sha256=FILES,bytes={k:(MODEL/k).stat().st_size for k in FILES},
                  machine=platform.machine(),affinity=sorted(os.sched_getaffinity(0)),
                  provider=enc.net.get_providers(),threads=1,onnxruntime=onnxruntime.__version__,
                  tokenizers=tokenizers.__version__,numpy=np.__version__,max_deviation=max_deviation,
                  wordpieces_with_specials=describe([len(enc.tokenizer.encode(t).ids) for t in prompts]),
                  encode_ms=measure(enc,prompts))
    points = np.stack([original[t] for t in prompts])
    for label,n,k in [('memory',2,1), ('intents',len(data),3),
                      ('events',json.loads((ROOT/'events.json').read_text())['index_events'],1)]:
        # Throughput by matrix shape. Values do not affect the size of the full scan.
        index = np.load(WORK/('event.npy' if label=='events' else 'intent.npy'))[:n]
        def search(point):
            scores = index @ point
            result = []
            for _ in range(k):
                i = scores.argmax()
                result.append(int(i))
                scores[i] = -np.inf
            return result
        report[label+'_scan_ms'] = dict(rows=len(index),k=k,**measure(search,points))
    archive = WORK/'all-MiniLM-L6-v2-arm64-qint8.zip'
    with ZipFile(archive,'w') as pack:
        for name in FILES:
            pack.writestr(ZipInfo(name),(MODEL/name).read_bytes(),compress_type=ZIP_DEFLATED)
    report['zip_bytes'] = archive.stat().st_size
    report['zip_sha256'] = hashlib.sha256(archive.read_bytes()).hexdigest()
    report['ort_python_package_bytes'] = sum(p.stat().st_size for p in
        (WORK/'runtime/onnxruntime').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    (ROOT/'speed.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__=='__main__':
    main()
