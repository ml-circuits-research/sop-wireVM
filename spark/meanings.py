"""Extract projected semantic features for literals present in the training partition."""
import argparse
import os
import subprocess
import json
from pathlib import Path
import numpy as np
from wirevm import corpus
from wirevm.literals import literals

ap = argparse.ArgumentParser()
ap.add_argument('--data', required=True)
ap.add_argument('--out', type=Path, required=True)
args = ap.parse_args()
tokens = sorted({w.lower() for d in args.data.split(',') for _, s, turns in corpus.load(d) if s=='train'
                 for t in turns for sop in t['circuits'] if sop for text in literals(sop) for w in text.split()})
source = """
import sys, json, spacy, numpy as np
nlp=spacy.load('en_core_web_lg', exclude=['tok2vec','ner','parser','tagger','lemmatizer','attribute_ruler'])
x=np.stack([nlp.vocab.get_vector(w) for w in json.load(sys.stdin)])
x=x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-8)
sys.stdout.buffer.write(np.rint(np.clip(x*384,-127,127)).astype(np.int8).tobytes())
"""
result = subprocess.run([os.environ['SOP_NLU_SYNTAX_PYTHON'], '-c', source],
                        input=json.dumps(tokens).encode(), stdout=subprocess.PIPE, check=True)
vectors = np.frombuffer(result.stdout, np.int8).reshape(len(tokens), 300)
ok = vectors.any(1)
np.savez_compressed(args.out, words=np.array(tokens)[ok], vectors=vectors[ok])
print(json.dumps(dict(tokens=len(tokens), covered=int(ok.sum()), bytes=args.out.stat().st_size)))
