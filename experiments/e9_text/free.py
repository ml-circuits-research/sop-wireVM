"""Free wire generation diagnostic. No reference response, reply list or reply retrieval."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from wirevm import decode_nl, literals, reading, textdata, vss
from wirevm.fields import Fields
from wirevm.compose import Compose
from wirevm.decode_vsa import DecodeVSA, same

PROBES = [
    ['Hello, how are you?', 'I am doing well. What can you help me with?'],
    ['I am looking for a birthday gift.', 'My sister loves gardening. What would you suggest?'],
    ['My name is Mira.', 'What is my name?'],
    ['I need help planning a trip to Paris.', 'Actually I meant Rome. Which city are we discussing?'],
    ['I feel anxious about my interview tomorrow.', 'Can you suggest a way to prepare?'],
    ['I have a question about my order.', 'Do you already know my order number?'],
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--models', required=True, type=Path)
    ap.add_argument('--strategy', choices=['wireVSS','circuitVSS','searchVSS'], default='wireVSS')
    ap.add_argument('--keep-sop', action='store_true', help='retain generated circuits for novelty scoring')
    ap.add_argument('--ask', action='append', help='repeat for subsequent turns')
    a = ap.parse_args()
    mode = 'wireVSS' if a.strategy == 'searchVSS' else a.strategy
    enc, net = vss.load(a.models / (mode+'.zip'))
    decoder = decode_nl.load(a.models / 'decodeNL.zip')
    if isinstance(enc, Fields):
        decode = Compose(enc, net, literals.load(a.models / 'literals.zip'))
        inventory = dict(literal_atoms=len(decode.values))
    else:
        dictionary = a.models / 'dictionary.zip'
        decode = DecodeVSA(enc, net, 'soda-spacy-v1', dictionary if dictionary.exists() else None,
                           reading.store().cache_key)
        inventory = dict(dictionary=len(decode.entries)-int(mode=='wireVSS'))
    conversations = [a.ask] if a.ask else PROBES
    prompts = [s for conversation in conversations for q in conversation for s in textdata.sentences(q)]
    parsed = dict(zip(prompts, reading.read(prompts)))
    if not all(parsed.values()):
        ap.error('the reader could not formalize at least one prompt')
    rows = []
    for session, conversation in enumerate(conversations):
        history = []
        available = set()
        for question in conversation:
            texts = textdata.sentences(question)
            history.extend(enc.turn(dict(role='speaker1', texts=texts, circuits=[parsed[t] for t in texts])))
            history.append(enc.atom('role:speaker2'))
            if isinstance(decode, Compose):
                available.update(v for t in texts for v in literals.literals(parsed[t]))
                decode.context(available)
            if a.strategy == 'searchVSS':
                variants = [c for c in decode.propose(history, 8) if c]
                back = reading.read([decoder.decode(c)[0] for c in variants])
                sop = next((c for c, check in zip(variants, back) if same(c, check)), None)
            else:
                sop = decode.propose(history)[0]
            reply = decoder.decode(sop)[0] if sop else ''
            rows.append(dict(session=session, prompt=question, text=reply, sop=sop))
            if sop:
                history.extend(enc.sentence(sop))
                history.append(enc.atom('end:sentence'))
            history.append(enc.atom('end:turn'))
    js = """
import {readFileSync} from 'node:fs'
const {validateSyntax} = await import(process.env.SOPLANG_NLU_ROOT + '/lib/syntax.mjs')
for (const {text, sop} of JSON.parse(readFileSync(0, 'utf8'))) {
  console.log(JSON.stringify(sop ? validateSyntax(text, sop).valid : false))
}
"""
    flags = subprocess.run(['node', '--input-type=module', '-e', js], input=json.dumps(rows),
                           text=True, capture_output=True, check=True).stdout.splitlines()
    outputs = reading.read([r['text'] for r in rows if r['text']])
    back = iter(outputs)
    totals = Counter()
    for row, flag in zip(rows, flags, strict=True):
        c = next(back) if row['text'] else None
        row['valid'] = json.loads(flag)
        row['same'] = same(c, row['sop'])
        totals.update(dict(valid=int(row['valid']), same=int(row['same']), stopped=int(bool(row['sop']))))
        if not a.ask and not a.keep_sop:
            row.pop('sop')
    print(json.dumps(dict(strategy=a.strategy, **inventory, turns=len(rows), distinct=len({r['text'] for r in rows}),
                          **totals, examples=rows), indent=2))


if __name__ == '__main__':
    main()
