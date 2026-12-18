"""Stage both retained archives. Only a selected checkpoint can become a default."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
import shutil
import tempfile
import zipfile

home=Path(os.environ['WORKDIR'])
recipe=sys.argv[1] if len(sys.argv)>1 else 'retained'
assert recipe in ('retained','steps','growth')
original=Path('../nlu-demo').resolve()
stage=Path(tempfile.mkdtemp(dir=home,prefix='stage-'))
site=stage/'docs'
shutil.copytree(original/'docs',site)
(stage/'scripts').mkdir()
shutil.copy(original/'scripts/build.mjs',stage/'scripts')
comp=site/'model-comparison'
read=lambda p:json.loads(p.read_bytes())
digest=lambda p:sha256(p.read_bytes()).hexdigest()
dump=lambda o:json.dumps(o,ensure_ascii=False,indent=2)+'\n'
mainfile=site/'build/manifest.mjs'
main=json.loads(mainfile.read_text().removeprefix('export default ').strip().rstrip(';'))
catalog=read(comp/'manifest.json')
receipts={}
kernel='experiments/references-3561b46fe21cd9b8'
hashes={k:digest(Path('experiments/references')/k) for k in ('network.mjs','propagation.mjs','space.mjs')}
assert all(digest(comp/kernel/k)==v for k,v in hashes.items())
for run in read(home/'runs'/(recipe+'.json')):
    mode=run['model']
    prev=main['active'][mode]
    if recipe=='steps' and mode=='toolVSS':
        continue
    folder=home/'runs'/mode/recipe/'5'
    old=home.parent/'seed-731'/prev['name']/str(prev['epoch'])
    if recipe=='steps':
        old=home/'runs'/mode/'retained/5'
    if recipe=='growth' and mode=='wireVSS':
        old=home/'runs'/mode/'steps/5'
    assert prev['sha256']==digest(old/'model.zip')==catalog['files'][prev['name']+'.zip']
    score=read(folder/'development.json')
    z=folder/'model.zip'
    h=digest(z)
    assert score['archive']==h==run['curve'][-1]['archive']
    with zipfile.ZipFile(z) as pack:
        assert sorted(pack.namelist())==['manifest.json','weights']
        info=json.loads(pack.read('manifest.json'))
        assert info['mode']==mode and info['variant']=='twice' and info['dataset']==prev['dataset']
        assert info['tensors']['op.weight']['shape'][0]==67
    name='twice-'+mode+'-'+h[:12]
    dev={k:[score['groups'][k][f] for f in ('success','total')] for k in prev['development']}
    before,after=Counter(),Counter()
    count=0
    with (old/'development.jsonl').open() as a,(folder/'development.jsonl').open() as b:
        for left,right in zip(map(json.loads,a),map(json.loads,b),strict=True):
            assert all(left[k]==right[k] for k in ('source','session','turn','text','domain'))
            before[left['source']]+=left['ok']
            after[right['source']]+=right['ok']
            count+=1
    assert sum(before.values())==prev['development']['all'][0]
    assert sum(after.values())==dev['all'][0] and count==20604
    promote=(run['best']['archive']==h and sum(after.values())>sum(before.values())
             and all(dev[k][0]>=prev['development'][k][0] for k in ('draw','dialog'))
             and all(not n or after[k] for k,n in before.items()))
    if recipe!='growth':
        assert promote==(mode=='wireVSS')
    else:
        # The owner's release threshold is at least one percentage point.
        promote=promote and 100*(sum(after.values())-sum(before.values()))>=count
    suffix={'retained':'','steps':' + setup turns','growth':' + growing memory'}[recipe]
    label=mode+' · 66 · long contexts'+suffix+('' if promote else ' · experimental')
    item=dict(name=name,arm='typed',mode=mode,dataset=prev['dataset'],epoch=5,
              variant='twice',label=label,seed=731,development=dev)
    assert name+'.zip' not in catalog['files'] and not (comp/'build'/(name+'.zip')).exists()
    shutil.copy(z,comp/'build'/(name+'.zip'))
    catalog['files'][name+'.zip']=h
    catalog['items'].append(item)
    if promote:
        main['active'][mode]={**item,'bytes':z.stat().st_size,'sha256':h}
        catalog['main'][mode]=name
    receipts[mode]=dict(name=name,mode=mode,comparisonOnly=not promote,previous=prev['name'],
        previous_sha256=prev['sha256'],sha256=h,seed=731,epoch=5,development=dev['all'],
        trace=digest(folder/'development.jsonl'),folder=kernel,hashes=hashes,recipe=recipe)

loader=comp/'loader.mjs'
text=loader.read_text()
legacy="item.name!==item.variant+'-'+item.mode"
if recipe=='retained':
    assert text.count(legacy)==1
else:
    assert text.count("item.mode+'-'+hash.slice(0,12)")==1
text=text.replace(legacy,"![item.variant+'-'+item.mode,item.variant+'-'+item.mode+'-'+hash.slice(0,12)].includes(item.name)")
text=text.replace('if(info.variant!==item.variant','if(info.dataset!==item.dataset||info.variant!==item.variant')
loader.write_text(text)
(comp/'manifest.json').write_text(dump(catalog))
release=sha256((dump(catalog)+text+main['release']).encode()).hexdigest()[:16]
for name in ('index.html','settings.html','chat.mjs','session.mjs','settings.mjs','worker.mjs',
             'model-comparison/index.html','model-comparison/studio.mjs','model-comparison/app.mjs',
             'model-comparison/worker.mjs'):
    file=site/name
    text=file.read_text().replace(main['release'],release)
    for path in ('chat.mjs','settings.mjs','session.mjs','worker.mjs','loader.mjs','studio.mjs','app.mjs'):
        if recipe=='retained':text=text.replace(path+'?v=785e5d22822b32d3',path+'?v='+release)
    file.write_text(text)
main['release']=release
mainfile.write_text('export default '+dump(main))
for mode,receipt in receipts.items():
    receipt['release']=release
    (stage/(mode+'.json')).write_text(dump(receipt))
(stage/'receipt.json').write_text(dump(receipts['toolVSS' if recipe=='growth' else 'wireVSS']))
print(stage)
