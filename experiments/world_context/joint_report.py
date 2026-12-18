"""Report both requested parts and their joint effect. Freeze admission before reading predictions."""
import sys
from metrics import OUT,ROOT
from collections import Counter,defaultdict
from joint_edition import collect,folder,read,destination,save,sha


def report(arm='development'):
    records=collect()[0]
    admitted={r['recipe_sha256']:r for r in records if r['disposition']=='probe'}
    pred={}
    for i in range(40,52):
        panel=read(folder/arm/f'{i}.json')
        assert panel['signature']==read(folder/'replay'/f'{i}.json')['signature']
        for t in panel['results']:
            assert t['key'] not in pred
            pred[t['key']]=t
    assert set(admitted)<=set(pred) and len(pred)<=240
    counts=defaultdict(Counter)
    for k,r in admitted.items():
        for model in ('toolVSS','wireVSS'):
            baseline='roles-toolVSS' if model=='toolVSS' else 'test-steps-wireVSS'
            v=pred[k][model]
            if arm=='development':
                archive=read(OUT/(baseline+'.json'))['archive']
            else:
                archive=read(ROOT/'runs'/model/arm/'5/training.json')['archive']
            assert v['archive']==archive
            first,second=v['checks']
            exact=int(v['strict'])
            assert not exact or (first and second and v['world'])
            for category in ('all',r['family'],'repeated_words' if r['same_train_words'] else 'unseen_words'):
                counts[model,category].update(requests=1,both=int(first and second),first_only=int(first and not second),
                    second_only=int(second and not first),neither=int(not first and not second),
                    exact_effect_and_text=exact,state=int(v['world']),refused=int(bool(v['refused'])))
    results=[]
    for (model,category),c in sorted(counts.items()):
        assert sum(c[k] for k in ('both','first_only','second_only','neither'))==c['requests']
        row=dict(model=model,category=category,**c,dev_csv=read(destination/'edition.json')['uncompressed_sha256']['dev.csv.gz'])
        if category=='all':print(row)
        results.append(row)
    save('joint-'+arm+'.csv',results)
    return {key:pred[key] for key in admitted}


def paired():
    left,right=map(report,('single-language','joint-language'))
    assert left.keys()==right.keys()
    info=read(OUT/'language-input.json')
    records=collect()[0]
    counts=defaultdict(Counter)
    for model in ('toolVSS','wireVSS'):
        a,b=[read(ROOT/'runs'/model/arm/'5/training.json') for arm in ('single-language','joint-language')]
        assert all(a[k]==b[k] for k in ('initial','order','updates','initial_steps','turns'))
        assert a['order']==info['order'] and a['spec']['optimizer']==b['spec']['optimizer']
        for row in records:
            if row['disposition']!='probe':continue
            key=row['recipe_sha256']
            assert row['split']=='dev'
            for field,readout in [('both',lambda t:all(t['checks'])),('strict',lambda t:t['strict'])]:
                x,y=[bool(readout(p[key][model])) for p in (left,right)]
                for group in ['all',row['family'],'repeated_words' if row['same_train_words'] else 'unseen_words']:
                    counts[model,group,field].update(n=1,single=int(x),joint=int(y),
                        wins=int(y and not x),losses=int(x and not y))
    rows=[dict(model=m,category=g,metric=f,**c,change_pp=round(100*(c['wins']-c['losses'])/c['n'],2))
          for (m,g,f),c in sorted(counts.items())]
    save('joint-paired.csv',rows)


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--paired'])
    paired() if sys.argv[1:] else report()
