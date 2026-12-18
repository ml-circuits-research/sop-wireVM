"""Compare frozen role observations to the two previously shipped policies on Sol sessions."""
import json,subprocess,sys,zipfile
from transfer_check import Cohort,ROOT,PANEL,TAGS,Path,key,read,sha,tags,summarize,save,public_keys
from metrics import OUT


def run(mode):
    assert mode in ('toolVSS','wireVSS')
    origin='growth' if mode=='toolVSS' else 'steps'
    earlier=ROOT/f'transfer-{origin}-{mode}'
    report=read(OUT/(earlier.name+'.json'))
    assert sha(earlier/'turns.json')==report['turns_sha256']
    known={key(r):r for r in read(earlier/'turns.json')}
    panel=Cohort(PANEL,Path('../sop-llm-dataset'),transfer=True)
    labels=tags(TAGS,panel.report)
    assert json.loads(json.dumps(panel.metadata))==report['admission']['panel']
    assert sha(TAGS)==report['admission']['tags']
    keys=public_keys(panel.groups)
    here=ROOT.parent/'role-observations/twice-731'/('roles-twice-'+mode)
    selected=read(here/'selected.json')
    path=here/str(selected['selected'])/'model.zip'
    assert sha(path)==selected['archive']
    with zipfile.ZipFile(path) as z:
        spec=dict(path=str(path),sha256=selected["archive"],dataset=json.loads(z.read("manifest.json"))["dataset"])
    out=ROOT/('transfer-roles-'+mode)
    seen={}
    with subprocess.Popen(['node',Path(__file__).with_suffix('.mjs'),json.dumps(spec)],
             stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
        try:
            for group in panel.groups:
                print(json.dumps(group),file=proc.stdin,flush=True)
                for x,r in zip(group,json.loads(proc.stdout.readline()),strict=True):
                    k=key(x)
                    assert k not in seen and r['key']==keys[k]
                    seen[k]=r
        finally:proc.stdin.close()
    assert proc.returncode==0 and seen.keys()==keys.keys()
    rows=[]
    for x in panel.targets():
        k=key(x)
        sid,turn=panel.original[k]
        r=known[sid,turn]
        assert r['categories']==labels[sid,turn]
        rows.append(dict(session=sid,turn=turn,categories=r['categories'],
                    base_own=r['candidate_own'],base_restored=r['candidate_restored'],
                    candidate_own=seen[k]['own'],candidate_restored=seen[k]['restored']))
    assert len(rows)==len(known)==515 and len({(r['session'],r['turn']) for r in rows})==515
    assert len({r['session'] for r in rows})==152
    out.mkdir(exist_ok=False)
    save(out/'turns.json',rows)
    save(out/'scores.json',dict(models=dict(base=report['models']['candidate'],
        candidate=dict(model=mode,arm='roles',archive=spec['sha256'])),panel=report['admission']['panel'],
        tags=sha(TAGS),turns_sha256=sha(out/'turns.json'),bootstrap=dict(seed=731,draws=5000,unit='session'),
        strict=summarize(rows)))


if __name__=='__main__':run(sys.argv[1])
