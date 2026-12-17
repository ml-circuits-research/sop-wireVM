import sys,subprocess
from recipes import *
from gemma_data import worker_codec,LIMITS

def generate(arm):
    menu=json.loads((DEST/arm/'menu.json').read_text())
    codec=worker_codec()
    best={}
    # Grouped generator only. Avoid buffering all returned search records.
    with (DEST/'timing-source.jsonl').open('w') as out:
        for group in supplements(menu['stamps'],('train','dev','test')):
            for r in group:
                if r['module'] in ('knowledge','paired'):print(json.dumps(r),file=out)
    with (DEST/'timing-source.jsonl').open() as records,subprocess.Popen(
            ['node',str(HERE/'longest.mjs'),arm],stdin=records,stdout=subprocess.PIPE) as child:
        for line in child.stdout:
            r=json.loads(line)
            for k in ('search','observed'):
                n=len(codec.encode(r[k]))+1
                if n+LIMITS['programTokens']>LIMITS['languageTokens']:raise ValueError('Overflow')
                if n>best.get(k,{}).get('tokens',0):
                    best[k]=dict(prompt=r[k],text=r['text'],module=r['module'],session=r['row'],tokens=n)
        if child.wait():raise RuntimeError('Failed to reproduce observations')
    for key,row in best.items():print(key,row['text'],row['tokens'])
    (DEST/(arm+'-longest.json')).write_text(json.dumps(best))
if __name__=='__main__':generate(sys.argv[1])
