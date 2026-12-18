"""Archive the two finished writing and checking passes without admitting any example."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, csv, gzip
from metrics import ROOT, read, sha
from growth_data import write_table

src = ROOT / 'board-language'
dest = Path('../sop-llm-dataset/dataset/assistant/editor-board-proposals-v1')
inventory = 'b7358fef2cf273aa2e9d15fb6355051c0845c0dcef6dd2f8321d325461e80bd5'


def collect():
    assert sha(src/'input.jsonl') == inventory
    intents = list(map(json.loads, (src/'input.jsonl').read_text().splitlines()))
    assert len(intents) == len({x['key'] for x in intents}) == len({x['before'] for x in intents}) == 1776
    outputs = {'train': [], 'dev': []}
    packets, prompts = [], {}
    for batch in range(111):
        rows = intents[batch*16:(batch+1)*16]
        actor = 'agy' if batch%2 else 'devin-swe2'
        other = 'devin-swe2' if batch%2 else 'agy'
        split = 'train' if batch < 96 else 'dev'
        result = {}
        for phase, provider in [('write',actor),('check',other)]:
            record = read(src/f'{phase}-{provider}'/f'{batch}.json')
            assert (record['provider'],record['phase']) == (provider,phase)
            assert record['keys'] == [r['key'] for r in rows] and len(record['answer']) == len(rows)
            prompt = sha256(record['system'].encode()).hexdigest()
            prompts[prompt] = record['system']
            packets.append(dict(split=split,batch=batch,phase=phase,provider=provider,
                                model=record['model'],time=record['at'],prompt_sha256=prompt,
                                request_sha256=record['signature']))
            result[phase] = record['answer']
        for i,r in enumerate(rows):
            assert r['split']==split and r['prior']>=10 and r['depth']>100
            outputs[split].append(dict(**r,intent_json=json.dumps(r['intent'],separators=(',',':')),
                batch=batch,row=i,writer=actor,checker=other,text=result['write'][i],
                peer=result['check'][i],disposition='unverified'))
            del outputs[split][-1]['intent']
    return outputs, packets, prompts


def main():
    assert __debug__
    outputs,packets,prompts = collect()
    counts = {split:dict(rows=len(rows),peer_yes=sum(r['peer']=='yes' for r in rows),
                         by_family=Counter(r['family'] for r in rows)) for split,rows in outputs.items()}
    dest.mkdir(exist_ok=False)
    hashes = {}
    for name,rows in {**outputs,'packets':packets}.items():
        filename = name+'.csv.gz'
        hashes[filename] = write_table(dest,filename,list(rows[0]),[r.values() for r in rows])
        raw = gzip.decompress((dest/filename).read_bytes())
        assert sha256(raw).hexdigest() == hashes[filename]
        assert list(csv.DictReader(raw.decode().splitlines(keepends=True))) == [
            {k:str(v) for k,v in row.items()} for row in rows]
    manifest = dict(module=dest.name,status='unverified',eligible=0,counts=counts,
                    inventory_sha256=inventory,uncompressed_sha256=hashes,prompts=prompts,
                    sources={k:sha(Path(__file__).with_name(k)) for k in
                             ('board_followups.mjs','return_language.mjs')})
    (dest/'edition.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(counts)


if __name__=='__main__':
    main()
