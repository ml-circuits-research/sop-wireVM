"""Stage independent test assets for the selected passes. Keep the previous preview intact."""
import json,sys,shutil,subprocess
from pathlib import Path
from train import DEST,SMALL,ARMS,sha,HERE
from extend import OUT,folder,curve,score,signature_now

def stage(smoke=False,language=None):
    root=OUT/('smoke' if smoke else 'verification')
    reader=root/'compare'
    reader.mkdir(parents=True,exist_ok=True)
    for f in ('packed.json','paired.jsonl',*ARMS):
        if not (reader/f).exists():(reader/f).symlink_to((DEST/f).resolve())
    site=root/'docs'
    preview=site/'model-comparison'
    if not (reader/'preview').exists():(reader/'preview').symlink_to(preview.resolve())
    shutil.copytree(DEST/'preview',preview,dirs_exist_ok=True)
    for f in (HERE/'ui').iterdir():shutil.copyfile(f,preview/f.name)
    (preview/'experiments/api').mkdir(parents=True,exist_ok=True)
    for f in ('engine.mjs','single.mjs','transport.mjs'):
        shutil.copyfile(HERE.parent/'api'/f,preview/'experiments/api'/f)
    for f in ('inference.mjs','restore-menu.mjs'):
        shutil.copyfile(HERE/f,preview/'experiments/compare'/f)
    manifest=json.loads((preview/'manifest.json').read_text())
    assert len(manifest['items'])==6
    if not smoke:
        choice=json.loads((OUT/'choice.json').read_text())
        for item in manifest['items']:
            arm,mode=item['arm'],item['mode']
            info=json.loads((folder(arm,mode)/'selection.json').read_text())
            assert info['implementation']==signature_now(arm)
            step=info['epoch']
            assert max(curve(arm,mode),key=score)['epoch']==step
            path=preview/'build'/(item['name']+'.zip')
            if step>3:shutil.copyfile(folder(arm,mode)/f'pass{step}.zip',path)
            assert sha(path)==info['archive']
            item.update(epoch=step)
        selected={m:choice['main'][m]+'-'+m for m in SMALL}
    else:
        selected={'toolVSS':'baseline-toolVSS','wireVSS':'typed-wireVSS'}
    if language:
        assert not smoke
        shutil.copytree(language,preview/'build/gemma',dirs_exist_ok=True)
        info=json.loads((preview/'build/gemma/model.json').read_text())
        assert info['arm']==choice['language']
        manifest['items'].append(dict(name='toolLLM',mode='toolLLM',arm=info['arm'],dataset=info['dataset']))
        selected['toolLLM']='toolLLM'
    for f,h in manifest['files'].items():
        if f not in [a+'-'+m+'.zip' for a in ARMS for m in SMALL]:
            assert sha(preview/'build'/f)==h,f
    manifest['files']={f.relative_to(preview/'build').as_posix():sha(f)
        for f in sorted((preview/'build').rglob('*')) if f.is_file()}
    manifest['main']=selected
    (preview/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    subprocess.run(['node','demo/selected.mjs',str(site)],check=True)

if __name__=='__main__':
    stage('--smoke' in sys.argv,OUT/'language/bundle' if '--language' in sys.argv else None)
