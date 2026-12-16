"""Audit observed input, proposed wires, realized order and round trip without a correctness oracle."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from wirevm import reading
from wirevm.decode_nl import align, features
from wirevm.decode_vsa import same
from wirevm.sop import parse


def validate(examples):
    js = """
import {readFileSync} from 'node:fs'
const {validateSyntax} = await import(process.env.SOPLANG_NLU_ROOT+'/lib/syntax.mjs')
for (const [text,circuit] of JSON.parse(readFileSync(0, 'utf8'))) {
  const result = validateSyntax(text, circuit)
  console.log(JSON.stringify({valid: result.valid, errors:result.errors}))
}
"""
    result = subprocess.run(['node','--input-type=module','-e',js],input=json.dumps(examples),
                            text=True,capture_output=True,check=True)
    return [json.loads(s) for s in result.stdout.splitlines()]


def audit(data):
    sentences = [(text, sop) for row in data['replies'] for text,sop in zip(row['realized'],row['output'],strict=True)]
    statuses = iter(validate(sentences))
    reread = iter(reading.read([text for text,_ in sentences],jobs=6))
    counts = Counter()
    for row in data['replies']:
        counts['turns']+=1
        counts['complete']+=row['status']=='complete'
        counts['wires']+=row['wires']
        counts['unbind_mismatch']+=row['drift']
        row['inspection']=[]
        for text,sop in zip(row['realized'],row['output'],strict=True):
            check, back = next(statuses),next(reread)
            words = [t for t,_ in features(sop)]
            aligned = align(words,text)
            order = aligned[0] if aligned else []
            match = same(back,sop)
            counts['sentences']+=1
            counts['native_valid']+=check['valid']
            counts['words_aligned']+=bool(aligned)
            counts['readback_match']+=match
            row['inspection'].append(dict(literals=words, order=order, native=check, readback=match,
                                          reread_if_different=None if match else back))
    return dict(counts=counts,**data)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('result',type=Path)
    args=ap.parse_args()
    print(json.dumps(audit(json.loads(args.result.read_text())),indent=2))
