"""Offline restaurant fixtures. Keep the listed order and vary the session, never the answer key."""
from pathlib import Path
import json,hashlib
from discover import files
from wirevm import reading,decode_nl
from wirevm.tools.dialogue import assertion
from mine import base
root=Path(__file__).parent
work=base.parent/'e41'
prompts=['What is the address?', 'What is its address?', 'And the address?', 'Can you tell me the address?',
         'What is the city?', 'Which city is it in?', 'And the city?', 'Can you tell me the city?']


def main():
    rows={}
    for name,ds in files():
        if name=='schema.json':
            continue
        for d in ds:
            for t in d['turns']:
                for f in t['frames']:
                    if f['service']!='Restaurants_1':
                        continue
                    for x in f.get('service_results',[]):
                        if all(k in x for k in ['restaurant_name','street_address','city']):
                            key=x['restaurant_name'],x['city']
                            rows.setdefault(key,dict(name=key[0],address=x['street_address'],city=x['city']))
        if len(rows)>=500:break
    catalog=list(rows.values())[:500]
    question=json.loads((base/'frequent.json').read_text())[3801][0]
    reader=reading.Readings('rvss')
    texts=sorted({r[k]+'.' for r in catalog for k in ['city','address']}|{question})
    sops=reader.read(texts,jobs=5,chunk=100)
    net=decode_nl.load(base.parent/'models/e29/wire12/8/decodeNL.zip')
    out=[net.decode(s)[0] if s else '' for s in sops]
    out=[o if t==question else assertion(o) for t,o in zip(texts,out)]
    back=reader.read(out,jobs=4)
    valid={t:s for t,s,o,b in zip(texts,sops,out,back) if s and o==t and s==b}
    assert question in valid
    kept=[r for r in catalog if all(r[k]+'.' in valid for k in ['city','address'])]
    print('retained',len(kept),'of',len(catalog),question,flush=True)
    d=dict(catalog=kept,query=dict(zip(prompts,reader.read(prompts))),outputs=valid,clarify=question)
    data=json.dumps(d).encode()
    (work/'fixtures.json').write_bytes(data)
    (root/'fixtures.json').write_text(json.dumps(dict(scanned=len(catalog),kept=len(kept),
            sha256=hashlib.sha256(data).hexdigest(),reader=reader.cache_key),indent=2)+'\n')

if __name__=='__main__':main()
