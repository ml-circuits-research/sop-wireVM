"""Paired outcome analysis. Resample complete sessions. Produce anonymized judge sheets after inference."""
from itertools import combinations
import csv,sys
import numpy as np
from shared import *

B=10000
def estimates(rows,modes,seed):
    # Collapse identical clusters before sampling for an exact, faster multinomial bootstrap.
    metrics=sorted(set().union(*(r['metrics'] for r in rows[modes[0]])))
    rng=np.random.default_rng(seed)
    result={}
    for name in metrics:
        groups={}
        for combo in zip(*[rows[m] for m in modes],strict=True):
            first=combo[0]
            assert len({(r['i'],r.get('source'),r.get('session'),r.get('turn'),r.get('text'),r.get('target')) for r in combo})==1
            if name not in first['metrics']:
                assert all(name not in r['metrics'] for r in combo)
                continue
            aggregate=groups.setdefault(first['i'],[0]*(len(modes)+1))
            aggregate[0]+=1
            for i,r in enumerate(combo,1):
                aggregate[i]+=int(r['metrics'][name])
        bag=Counter(map(tuple,groups.values()))
        sizes=np.array(list(bag.values()))
        unique=np.array(list(bag.keys()))
        total=sizes@unique
        draws=rng.multinomial(sizes.sum(),sizes/sizes.sum(),size=B)@unique
        samples=100*draws[:,1:]/draws[:,[0]]
        actual=100*total[1:]/total[0]
        def summary(center,ys):
            lo,hi=np.quantile(ys,[.025,.975])
            return [round(float(x),3) for x in (center,lo,hi)]
        result[name]=dict(n=int(total[0]),clusters=len(groups),
            counts={m:int(total[i+1]) for i,m in enumerate(modes)},
            percent={m:summary(actual[i],samples[:,i]) for i,m in enumerate(modes)},
            differences={modes[j]+' - '+modes[i]:summary(actual[j]-actual[i],samples[:,j]-samples[:,i])
                         for i,j in combinations(range(len(modes)),2)})
    return result

def add_breakdowns(rows):
    for r in rows:
        m=r['metrics']
        if 'style' in r:
            m['style_'+r['style']]=m['all_steps']
            continue
        ops={w.type for w in parse(r['target'])}
        if 'tool.dialog-recall' in ops:
            m['recall_known' if int(r['turn']) else 'recall_empty']=m['success']
        if 'tool.dialog-name' in ops:
            m['remember']=m['success']
        if r['source']=='soda':
            m['soda']=m['success']
        if r['source']=='generated':
            m['generated']=m['success']
        if 'tool.draw-help' in ops or 'tool.draw-examples' in ops:
            m['catalog']=m['success']
        if 'tool.draw-bar' in ops:
            m['chart']=m['success']
        if 'tool.draw-arrow' in ops:
            m['arrow']=m['success']
        if 'tool.draw-delete' in ops:
            m['delete']=m['success']

def blind(rows,modes,destination=HERE):
    # No selection on program correctness, agreement or output text.
    pool=[i for i,r in enumerate(rows[modes[0]]) if r['source']=='soda']
    selected=sorted(pool,key=lambda i:digest('editor-blind.731.'+rows[modes[0]][i]['session']))[:30]
    sheet=['# Conversații pentru evaluare oarbă','',
       'Cele 30 de mesaje în engleză provin din SODA. Fiecare apare singur într-o sesiune nouă.',
       'Amestecăm ordinea separat la fiecare întrebare. Alege răspunsurile care sună firesc și se potrivesc. '
       'Poți alege mai multe dacă sunt la fel de bune, ori niciunul. Aceste note nu intră la antrenare.','']
    key=[]
    for n,index in enumerate(selected,1):
        question=rows[modes[0]][index]
        order=sorted(modes,key=lambda m:digest('editor-order.731.'+str(n)+m))
        key.append([n,*order])
        sheet.append('**'+str(n)+'** '+question['text'].replace('<','&lt;'))
        sheet.append('')
        for i,model in enumerate(order,1):
            row=rows[model][index]
            response=row['reply'] or '∅'
            sheet.append(str(i)+'. '+response.replace('<','&lt;'))
        sheet.append('')
    (destination/'blind.md').write_text('\n'.join(sheet))
    with (WORK/'blind-key.csv').open('w') as out:
        csv.writer(out).writerows(key)

def main(modes):
    if V2:raise ValueError('Use compare_all.py for editor-v2')
    output=dict(dataset=fingerprint(),replicates=B,interval='percentile 95%, resampled by session, conditional on fixed fit')
    for title,ending in [('requests',''),('dialogues','-wording')]:
        rows={m:json.loads((WORK/(m+'-test'+ending+'.json')).read_text()) for m in modes}
        for v in rows.values():
            add_breakdowns(v)
        results=estimates(rows,modes,731)
        output[title]=results
        for name in ['success','board','speech','multiple','all_steps','recall_known']:
            if name in results: print(name,results[name],flush=True)
        if len(modes)==3 and not ending:
            blind(rows,modes)
    target=(HERE if len(modes)==3 else WORK)/'comparison.json'
    target.write_text(json.dumps(output,indent=2)+'\n')

if __name__=='__main__':
    main(sys.argv[1:] or ['toolVSS','wireVSS','toolLLM'])
