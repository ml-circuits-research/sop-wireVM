"""Stage the exact public type observer used by the role experiment."""
from collections import Counter
from pathlib import Path
import json,os,shutil,subprocess,sys,tempfile,zipfile
from metrics import ROOT,OUT,sha,read

preview=sys.argv[1:]==['--preview']
assert preview or not sys.argv[1:]
stage=Path(tempfile.mkdtemp(dir=ROOT,prefix='preview-roles-' if preview else 'stage-roles-'))
site=stage/'docs'
base=Path('../nlu-demo')
shutil.copytree(base/'docs',site)
(stage/'scripts').mkdir()
shutil.copy(base/'scripts/build.mjs',stage/'scripts')
comp=site/'model-comparison'
manifest=site/'build/manifest.mjs'
main=json.loads(manifest.read_text().removeprefix('export default ').strip().rstrip(';'))
catalog=read(comp/'manifest.json')
assert main['release']=='0603b0aac9ef98fc'
kernel='experiments/references-3561b46fe21cd9b8'
hashes={k:sha(Path('experiments/references')/k) for k in ('network.mjs','space.mjs','propagation.mjs')}
for k,h in hashes.items():assert sha(comp/kernel/k)==h
for k in ('browser/editor-wires.mjs','browser/sop-world-instance.mjs','browser/policy-contract.mjs',
          'browser/knowledge-context.mjs','sopworld/src/parser.mjs','experiments/schema_tools/frames.mjs'):
    assert sha(comp/k)==sha(Path(k))
roles=ROOT.parent/'role-observations'
options=json.loads(subprocess.check_output(['node','--input-type=module','-e',
  "import{editionOptions}from './experiments/role-observations/replay.mjs';const {pack,...result}=editionOptions('roles');console.log(JSON.stringify(result))"]))
asset='role-observations.json'
assert options['packDigest']==sha(roles/asset)
catalog['files'][asset]=options['packDigest']
shutil.copy(roles/asset,comp/'build'/asset)
provider=Path('browser/experimental/role-observations/provider.mjs')
(comp/provider).parent.mkdir(parents=True,exist_ok=True)
shutil.copy(provider,comp/provider)
wrapper=Path('experiments/role-observations/reference-policy.mjs')
(comp/wrapper).parent.mkdir(parents=True,exist_ok=True)
code=wrapper.read_text()
assert code.count('../references/network.mjs')==1
(comp/wrapper).write_text(code.replace('../references/network.mjs','../'+kernel.split('/')[-1]+'/network.mjs'))

def dump(x):return json.dumps(x,ensure_ascii=False,indent=2)+'\n'


receipts={}
for mode,recipe in [('wireVSS','steps'),('toolVSS','growth')]:
    current=main['active'][mode]
    name='roles-twice-'+mode
    folder=roles/'twice-731'/name
    if preview:
        epoch=5 if mode=='toolVSS' else 3
    else:
        selected=read(folder/'selected.json')
        epoch=selected['selected']
        assert epoch==len(selected['curve'])-1==selected['curve'].index(max(selected['curve']))+1
        frozen=read(OUT/f'roles-{mode}.json')
        assert selected['archive']==frozen['archive'] and selected['curve']==frozen['curve']
    trial=folder/str(epoch)
    model=trial/'model.zip'
    h=sha(model)
    dev=read(trial/'development.json')
    assert dev['trace']==sha(trial/'development.jsonl') and dev['archive']==h
    if not preview:assert h==selected['archive']
    old=ROOT/'runs'/mode/recipe/'5'
    assert current['sha256']==sha(old/'model.zip')==catalog['files'][current['name']+'.zip']
    assert current['dataset']==options['sourceMenu']
    counts={k:[dev['groups'][k][i] for i in ('success','total')] for k in current['development']}
    before,after=Counter(),Counter()
    with (old/'development.jsonl').open() as a,(trial/'development.jsonl').open() as b:
        n=0
        for x,y in zip(map(json.loads,a),map(json.loads,b),strict=True):
            assert all(x[k]==y[k] for k in ('source','session','turn','domain'))
            before[x['source']]+=x['ok']
            after[y['source']]+=y['ok']
            n+=1
    assert n==20604 and sum(before.values())==current['development']['all'][0]
    assert counts['all']==[sum(after.values()),n]
    promote=(100*(sum(after.values())-sum(before.values()))>=n and
             all(counts[k][0]>=current['development'][k][0] for k in ('draw','dialog')) and
             all(not amount or after[k] for k,amount in before.items()))
    with zipfile.ZipFile(model) as z:
        info=json.loads(z.read('manifest.json'))
        assert info['dataset']==dev['dataset'] and info['mode']==mode and info['variant']=='twice'
        assert info['tensors']['op.weight']['shape'][0]==67
    item=dict(name='twice-'+mode+'-'+h[:12],arm='typed',variant='twice',dataset=dev['dataset'],
              mode=mode,epoch=epoch,development=counts,seed=731,roleOptions=options,
              label=mode+' · 66 · role evidence'+('' if promote else ' · experimental'))
    filename=item['name']+'.zip'
    assert filename not in catalog['files'] and not (comp/'build'/filename).exists()
    shutil.copy(model,comp/'build'/filename)
    catalog['files'][filename]=h
    catalog['items'].append(item)
    if promote:
        main['active'][mode]={**item,'bytes':model.stat().st_size,'sha256':h}
        catalog['main'][mode]=item['name']
    receipts[mode]=dict(name=item['name'],mode=mode,comparisonOnly=not promote,previous=current['name'],
        previous_sha256=current['sha256'],sha256=h,seed=731,epoch=epoch,development=counts['all'],
        trace=dev['trace'],folder=kernel,hashes=hashes,recipe='roles',preview=preview)

loader=comp/'loader.mjs'
text=loader.read_text()
assert text.count('  const runtime=await restoreMenu(')==1
text=text.replace('  const runtime=await restoreMenu(','  let runtime=await restoreMenu(')
text=text.replace('  const config=runtime.lib?.config??runtime.host',"""  if(!external&&item.roleOptions){
    const options=item.roleOptions
    if(options.arm!=='roles'||item.arm!=='typed'||item.variant!=='twice'||
       options.packDigest!==files['role-observations.json'])throw Error('Incorrect observation pack')
    const {referencePolicy}=await import('./experiments/role-observations/reference-policy.mjs')
    const active=await referencePolicy(runtime,{...options,pack:await load('role-observations.json')})
    if(active.version.dataset!==item.dataset)throw Error('Observation contract mismatch')
    runtime=active.runtime
  }
  const config=runtime.lib?.config??runtime.host""")
assert 'Observation contract mismatch' in text
loader.write_text(text)
(comp/'manifest.json').write_text(dump(catalog))
from hashlib import sha256
release=sha256((dump(catalog)+text+main['release']+sha(provider)+sha(comp/wrapper)).encode()).hexdigest()[:16]
for name in ('index.html','settings.html','chat.mjs','session.mjs','settings.mjs','worker.mjs',
             'model-comparison/index.html','model-comparison/studio.mjs','model-comparison/app.mjs',
             'model-comparison/worker.mjs'):
    page=site/name
    page.write_text(page.read_text().replace(main['release'],release))
main['release']=release
manifest.write_text('export default '+dump(main))
for mode,r in receipts.items():
    r['release']=release
    (stage/(mode+'.json')).write_text(dump(r))
(stage/'receipt.json').write_text(dump(receipts['toolVSS']))
print(stage)
