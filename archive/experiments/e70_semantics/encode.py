"""Create one point per distinct literal. Never put the answers into the event index."""
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter
import numpy as np
from wirevm.tools.semantic import Encoder, FILES, REVISION
from wirevm.tools.expectations import literal
from bootstrap import published
from verify import rows, sides

ROOT = Path(__file__).resolve().parent
WORK = Path(os.getenv('E70','../external-data/wirevm/e70'))
MODEL = WORK/'model'


def panel():
    spec = json.loads((ROOT/'frozen.json').read_text())
    assert hashlib.sha256((ROOT/'protocol.md').read_bytes()).hexdigest()==spec['protocol_sha256']
    return list(published(spec['domain'],spec['manifest_sha256']))


def clinc(split):
    from experiments.e60_intents.train import rows as prompts
    from experiments.e60_intents.read import data
    original = data()
    for seq,meta,label,circuits in prompts(split):
        text, name = original[meta['split']][int(meta['row'])]
        assert name == meta['intent']
        yield seq,text,label,circuits


def sources(domain):
    if domain == 'memory':
        return sorted({r[k] for r in panel() for k in ('s0','s1','s2','s3','user_question','assistant_question')})
    if domain == 'intent':
        return sorted({text for split in ('train','test') for _,text,_,c in clinc(split) if c})
    assert domain == 'event'
    vocabulary = [literal(t) for t,_ in sides()]
    return sorted({vocabulary[int(r['head_id'])] for section in ('construction','test')
                   for r in rows(section) if r['usable']=='1'})


def init():
    global encoder
    encoder = Encoder(MODEL)


def encode_batch(texts):
    return np.stack([encoder(text) for text in texts])


def vectors(domain):
    labels = json.loads((WORK/(domain+'.texts')).read_text())
    points = np.load(WORK/(domain+'.npy'))
    assert points.shape==(len(labels),384)
    assert np.allclose(np.linalg.norm(points,axis=1),1.,atol=1e-5)
    return dict(zip(labels,points,strict=True))


def run(domains):
    for domain in domains:
        labels = sources(domain)
        print(domain,len(labels),flush=True)
        start = perf_counter()
        with ProcessPoolExecutor(12,initializer=init) as pool:
            points = np.concatenate(list(pool.map(encode_batch,(labels[i:i+128] for i in range(0,len(labels),128)))))
        (WORK/(domain+'.texts')).write_text(json.dumps(labels))
        np.save(WORK/(domain+'.npy'),points)
        print(domain,points.shape,perf_counter()-start,flush=True)


if __name__=='__main__':
    run(sys.argv[1:] or ['memory','intent','event'])
