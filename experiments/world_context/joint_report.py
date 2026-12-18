"""Report both requested parts and their joint effect. Freeze admission before reading predictions."""
from collections import Counter,defaultdict
from joint_edition import collect,folder,read,destination,save,sha


def report():
    records=collect()[0]
    admitted={r['recipe_sha256']:r for r in records if r['disposition']=='probe'}
    pred={}
    for i in range(40,52):
        panel=read(folder/'development'/f'{i}.json')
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
            from metrics import OUT
            assert v['archive']==read(OUT/(baseline+'.json'))['archive']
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
    save('joint-development.csv',results)


if __name__=='__main__':report()
