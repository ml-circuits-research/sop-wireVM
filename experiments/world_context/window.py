"""Cold decisions on recorded successful training turns, using CPU/Wasm only."""
import csv,json,subprocess,tempfile,zipfile
from pathlib import Path
import numpy as np
from curate import Edition
from metrics import OUT,ROOT,read,sha

def sample():
    """Freeze the archived cohort. Select on length before looking at any scores."""
    with (OUT/'simulated-positions.csv').open() as f:
        turns=[r for r in csv.DictReader(f) if r['stop']==r['committed']=='True']
    selected={}
    def key(r):return r['source'],r['session'],r['turn']
    for target in (64,128,192,256,320,384,448,512):
        r=max((t for t in turns if int(t['positions'])<=target),key=lambda t:int(t['positions']))
        selected[key(r)]=int(r['positions'])
    assert len(selected)==8
    rows=[]
    for source in read(OUT/'simulated-positions.json')['sources']:
        name=source['source']
        if not any(k[0]==name for k in selected):continue
        edition=Edition(Path('../sop-llm-dataset/dataset/assistant')/name)
        assert edition.stamp==source and edition.info['purpose']=='training'
        for _,g in edition.sessions():
            for u in g['turns']:
                r=u['row']
                if (name,r['session'],r['turn']) not in selected:continue
                n=selected.pop((name,r['session'],r['turn']))
                assert not r['error'] and int(r['positions'])==n
                results=[a['action']+('\n'+a['result'] if a['result'] else '')
                         for a in u['attempts'] if a['action']]
                rows.append(dict(source=name,session=r['session'],turn=r['turn'],n=n,
                                 public=r['public_context'],results=results))
    assert not selected
    return sorted(rows,key=lambda r:r['n'])


def timing_only(model,dst,size):
    """Add random rows only in a temporary CPU benchmark. Never exported to the demo."""
    with zipfile.ZipFile(model) as z:
        data={k:z.read(k) for k in z.namelist()}
    manifest=json.loads(data['manifest.json'])
    pos=manifest['tensors']['pos.weight']
    start=pos['offset']
    n,d=pos['shape']
    assert n==256 and size>n
    end=start+n*(4+d)
    raw=data['weights']
    rng=np.random.default_rng(731)
    scales=np.full(size-n,0.001,dtype='<f4').tobytes()
    entries=rng.integers(-127,128,size=(size-n,d),dtype='i1').tobytes()
    data['weights']=raw[:start+4*n]+scales+raw[start+4*n:end]+entries+raw[end:]
    pos['shape'][0]=size
    for t in manifest['tensors'].values():
        if t['offset']>=end:t['offset']+=(size-n)*(4+d)
    data['manifest.json']=json.dumps(manifest).encode()
    with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as z:
        for k,v in data.items():z.writestr(k,v)


def main():
    rows=sample()
    models={}
    for model,arm in [('toolVSS','growth'),('wireVSS','steps')]:
        root=ROOT/'runs'/model/arm/'5'
        archive=sha(root/'model.zip')
        assert archive==read(root/'training.json')['archive']
        models[model]=dict(path=str(root/'model.zip'),archive=archive)
    with tempfile.TemporaryDirectory() as tmp:
        bench=Path(tmp)/'timing-only.zip'
        timing_only(models['wireVSS']['path'],bench,512)
        report=json.loads(subprocess.check_output(['node',Path(__file__).with_suffix('.mjs')],
            text=True,input=json.dumps(dict(rows=rows,models=models,bench=str(bench)))))
    (OUT/'window.json').write_text(json.dumps(report,indent=2)+'\n')
    for r in report['timings']:print(r['model'],r['n'],r['p50_ms'],r['p95_ms'])

if __name__=='__main__':main()
