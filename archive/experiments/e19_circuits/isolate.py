"""Locate prediction, unbinding and surface errors on matched, teacher-forced turn pairs."""
from collections import Counter
import json,re,sys

import numpy as np
import torch

from evaluate import load,predict,validate,decode_nl
from recovery import root,base,write,relative
from wirevm import reading,corpus
from wirevm.reply import ReplyFields, ReplyDecoder
from wirevm.compose import materialize
from wirevm.sop import parse
from wirevm.stream import convert


def cases(name,split,limit):
    used=0
    for _,part,ts in corpus.load(name):
        if part!=split or not all(all(t['circuits']) for t in ts):continue
        seq=convert(ts)
        ix=[i for i,t in enumerate(seq) if i and t['role']=='assistant']
        if len(ix)<2:continue
        i=ix[len(ix)//2-1]
        yield seq[:i],seq[i]
        used+=1
        if used>=limit:return


def words(text):
    return re.findall(r"[^\W_]+",text.casefold())


def collect(results):
    counts=Counter()
    for row,valid in zip(results,validate(results),strict=True):
        counts.update(row['stats'])
        counts['native']+=int(valid)
    return dict(counts)


@torch.inference_mode()
def run(variant,labels):
    path=root/variant
    report=json.loads((path/'train.json').read_text())
    models=base/'models'
    vocab=json.loads((models/'e16/current/vocab.json').read_text())
    enc=ReplyFields(report['arguments']['dim'],reading.declared_schema())
    decoder=ReplyDecoder(enc,vocab)
    nl=decode_nl.load(models/'e16/current/decodeNL.zip')
    networks={label:load(models/'e19'/variant/(label+'.zip')) for label in labels}
    output={}
    for name,split in [('paired-social','train'),('paired-social','test'),('soda-spacy-v1','test')]:
        result={label:[] for label in ('gold','oracle',*labels)}
        for ts,t in cases(name,split,202):
            history=[enc.reply(x['circuits']) for x in ts]
            roles=[('user','assistant','system').index(x['role']) for x in ts]
            decoder.context(v for prev in ts if prev['role']=='user'
                            for s in prev['circuits'] for w in parse(s) for _,v in w.strings())
            vector=enc.reply(t['circuits'])
            truth=list(map(relative,t['circuits']))
            literal=lambda r:[v for circuit in r for _,slots in circuit for _,kind,v in slots if kind=='str']
            for label,records in result.items():
                if label=='gold':
                    rows=truth
                else:
                    x=vector if label=='oracle' else predict(networks[label],history,roles).cpu().numpy()
                    rows=decoder.reply(x) or []
                sops=list(map(materialize,rows))
                sentences=[nl.decode(s)[0] for s in sops]
                exact=rows==truth
                matched=words(' '.join(sentences))==words(t['text'])
                scores=dict(n=1,same_parts=int(len(rows)==len(truth)),same_spans=int(list(map(len,rows))==list(map(len,truth))),
                            circuit_exact=int(exact),literal_sequence=int(literal(rows)==literal(truth)),
                            text_exact=int(matched),text_error_with_exact_circuit=int(exact and not matched))
                records.append(dict(output=sops,sentences=sentences,stats=scores))
        output[name+'-'+split]={k:collect(records) for k,records in result.items()}
        for label,stats in output[name+'-'+split].items():
            print(name,split,label,stats['n'],stats['circuit_exact'],stats['text_exact'],stats['native'],flush=True)
        write(path/'isolate.json',output)


if __name__=='__main__':
    torch.set_num_threads(1)
    run(sys.argv[1],sys.argv[2:])
