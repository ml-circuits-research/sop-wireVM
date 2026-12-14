"""Compact tables with the same denominators and explicit exclusions."""
from panel import root
from blind import tags
import csv,json

def read(name):
    return json.loads((root/(name+'.json')).read_text())

def table(path,rows):
    with (root/(path+'.csv')).open('w') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def run():
    output=[]
    inventory=[]
    for tag in tags+['point-mix-2000','point12-mix-2000','wire-mix-2000']:
        scores=read(tag+'-quality')
        for d,n in [('soda',1536),('social',131)]:
            stats=scores[d]
            assert stats['denominators']['total']==n
            output.append(dict(tag=tag,group=d,**stats['denominators'],**stats['metrics']))
        if (root/(tag+'-novelty.json')).exists():
            s=read(tag+'-novelty')['soda']
            inventory.append(dict(tag=tag,**{k:s[k] for k in ('reply','wire','new_wire','with_new_wire',
                'distinct_new_wire','distinct_new_shape','distinct_new_literal_pair','distinct_new_edge','distinct_new_circuit')}))
    table('generation',output)
    table('novelty',inventory)
    table('memory',[dict(tag=t,**read(t+'-quality')['contrast']) for t in tags])
    table('contexts',[dict(tag=t,choice=read(t+'-likelihood')['four_way_top1'],
          ppl=read(t+'-likelihood')['four_way_ppl'],prior=read(t+'-history')['preferred']) for t in tags if not t.endswith('-recent')])
if __name__=='__main__':run()
