"""Compare unmodified model outputs after strict execution. Development only."""
from collections import Counter
import json,sys
from results import records,report,PUB,load,manifest

def run(short,forms):
    layers=['wireVSS-state','luna-state','haiku-state','luna-wire','haiku-wire']
    if short:layers.append('sonnet-wire')
    if forms:layers.extend(['luna-forms','haiku-forms'])
    panel=load(PUB/'short.json') if short else manifest()[1]
    ref,info=records('wireVSS-state')
    if short:ref={k:v for k,v in ref.items() if k[0] in panel['ids']}
    data={}
    for layer in layers:
        wire=layer.endswith(('-wire','-forms'))
        rows,version=records(layer,short=short and wire)
        if short and not wire:rows={k:v for k,v in rows.items() if k[0] in panel['ids']}
        assert rows.keys()==ref.keys() and len(rows)==panel['turns'] and info['menu']==version['menu']
        result=report(rows,ref if layer!='wireVSS-state' else None)
        if wire:
            first=[row['trace'][0] for row in rows.values()]
            result['first_step']=dict(rejected=sum(bool(s['error']) for s in first),
                errors=Counter(s['error'] for s in first if s['error']),
                stop=sum(s['raw'].strip()=='STOP' for s in first),
                exact=sum(s['call']==row['target'][0] for s,row in zip(first,rows.values(),strict=True)))
        data[layer]={'version':version,**result}
        print(layer,result['strict'],result['n'],result['proof_flips'],result.get('first_step',{}).get('rejected'),result.get('execution',{}).get('usd'))
    assert len({s['version']['engine'] for k,s in data.items() if k.endswith('-wire')})==1
    if forms:assert data['luna-forms']['version']['engine']==data['haiku-forms']['version']['engine']
    dest=PUB/('single-short.json' if short else 'single.json')
    dest.write_text(json.dumps(dict(panel=panel['sha256'],results=data),indent=2)+'\n')
if __name__=='__main__':run('--short' in sys.argv,'--forms' in sys.argv)
