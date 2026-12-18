"""Stage and verify two graph policies. Never install into the checked-out site."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import mkdtemp

REF = Path(__file__).resolve().parents[1]
VM = REF.parents[1]
DEMO = VM.parent/'nlu-demo'
BASE = '3a4296d47f157ba3c2798820e64ddd7c14eb8e25'
ROOT = Path(os.environ['R']).resolve(strict=True)
MODES = ('toolVSS','wireVSS')
SEED = 731
sys.path.insert(0,str(REF))
from final import load, short, verified
from measure import digest, paired, selected


def write(path, data):
    with path.open('x') as f:
        print(json.dumps(data,indent=2,ensure_ascii=False),file=f)


def check_demo():
    def git(*args):
        return subprocess.check_output(['git','-C',str(DEMO),*args],text=True).strip()
    assert git('rev-parse','HEAD')==BASE and not git('status','--porcelain')
    manifest = load(DEMO/'docs/model-comparison/manifest.json')
    assert manifest['main']==dict(toolVSS='linked-toolVSS',wireVSS='typed-wireVSS')
    return manifest


def record(mode, limit):
    """Build a local prefix for rehearsal only. Final uses the actual completed fit."""
    stem = 'twice-'+mode
    folder = ROOT/f'seed-{SEED}'/stem
    rows = []
    spec = None
    complete = None
    if limit is None:
        complete = verified(folder)
        selected(stem,SEED)
        limit = len(complete['curve'])
    for epoch in range(1,limit+1):
        current = folder/str(epoch)
        tr,dev = [load(current/(name+'.json')) for name in ('training','development')]
        assert tr['epoch']==dev['epoch']==epoch and tr['model']==mode
        assert tr['variant']=='twice' and digest(current/'model.zip')==tr['archive']==dev['archive']
        assert tr['spec']['seed']==SEED and tr['spec']['native']['arm']=='typed'
        if spec is None:
            spec = tr['spec']
            for name,expected in spec['source'].items():
                assert digest(REF/name)==expected,name
            for name,expected in spec['scorer'].items():
                assert digest(REF.parent/'compare'/name)==expected,name
        assert tr['spec']==spec
        rows.append(dict(epoch=epoch,archive=tr['archive'],order=tr['order'],**short(dev['groups'])))
    best = max(rows,key=lambda row:row['all'][0])['epoch']
    local = dict(selected=best,curve=rows,seed=SEED,dataset=spec['native']['dataset'])
    if complete is not None:
        assert all(complete[k]==v for k,v in local.items())
        local = complete
    else:
        local['rehearsal_through_epoch'] = limit
    _,control = selected('control-'+mode,SEED)
    local['vs_control_dev'] = paired(control/'development.jsonl',folder/str(best)/'development.jsonl')
    return local


def mirror(work):
    # Run the existing, unchanged single-policy installer twice. Isolate its
    # input website and development records from the checked-out projects.
    ref = work/'sop-wireVM/experiments/references'
    (ref/'results/round').mkdir(parents=True)
    for name in ('release.mjs','release-select.mjs','release-check.mjs','release-cases.py',
                 'network.mjs','space.mjs','propagation.mjs'):
        shutil.copyfile(REF/name,ref/name)
    for target in ('browser','node_modules','experiments/turn-audit',
                   'experiments/schema_tools','experiments/api-ui'):
        (work/'sop-wireVM'/target).symlink_to(VM/target,target_is_directory=True)
    # The controls become interactive before a blob-backed SVG necessarily
    # finishes decoding. Wait for the actual image, retain every assertion,
    # and report Chromium exceptions even when their serialized value is {}.
    smoke = (REF.parent/'compare/chromium.mjs').read_text()
    width = "    if(!article||!article.querySelector('pre')||!pane.querySelector('img').naturalWidth)"
    failure = "  if(!result.result?.result?.value)throw Error("
    assert smoke.count(width)==smoke.count(failure)==1
    smoke = smoke.replace(width,"    await pane.querySelector('img').decode()\n"+width)
    smoke = smoke.replace(failure,"  if(result.result?.exceptionDetails||!result.result?.result?.value)throw Error(")
    compare = ref.parent/'compare'
    compare.mkdir()
    (compare/'results').symlink_to(REF.parent/'compare/results',target_is_directory=True)
    (compare/'chromium.mjs').write_text(smoke)
    (work/'external-data').symlink_to(VM.parent/'external-data',target_is_directory=True)
    return ref


def stage(work,preview):
    source = DEMO
    receipts = {}
    for mode,limit in zip(MODES,preview or [None,None],strict=True):
        area = work/mode
        ref = mirror(area)
        (area/'nlu-demo').symlink_to(source,target_is_directory=True)
        name = 'twice-'+mode
        write(ref/'results/round'/f'{name}-{SEED}-selection.json',record(mode,limit))
        result = subprocess.check_output(['node',ref/'release.mjs',name,str(SEED)],text=True)
        source = Path(result.strip()).resolve(strict=True)
        assert source.parent==work.parent
        rec = load(source/'receipt.json')
        assert rec['name']==name and rec['epoch']==rec['decision']['promotion']
        if preview:
            assert rec['epoch']==limit,'Requested rehearsal checkpoint failed the promotion rule'
        receipts[mode] = rec
        print('Staged',mode,rec['epoch'],rec['sha256'],file=sys.stderr)
    return source,receipts


def verify(work,site,receipts,original):
    catalog = load(site/'docs/model-comparison/manifest.json')
    assert catalog['items'][:len(original['items'])]==original['items']
    assert all(catalog['files'][k]==v for k,v in original['files'].items())
    assert catalog['main']=={mode:'twice-'+mode for mode in MODES}
    assert set(catalog['files'])-set(original['files'])=={f'twice-{mode}.zip' for mode in MODES}
    version = receipts['wireVSS']['release']
    checks = {}
    for mode in MODES:
        # Both checks serve the final, combined site. Each probe uses only its
        # own trace and the combined cache version. Original receipts are intact.
        area = work/mode
        probe = area/'probe'
        probe.mkdir()
        for name in ('docs','scripts'):
            (probe/name).symlink_to(site/name,target_is_directory=True)
        write(probe/'receipt.json',dict(receipts[mode],release=version))
        script = area/'sop-wireVM/experiments/references/release-check.mjs'
        result = json.loads(subprocess.check_output(['node',script,probe],text=True))
        assert result['main']==catalog['main'] and result['release']==version
        checks[mode] = result
        print('Checked',mode,result['browserParity'],file=sys.stderr)
    assert check_demo()==original
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument('--preview',type=int,nargs=2,metavar=('TOOL_EPOCH','WIRE_EPOCH'))
    command.add_argument('--final',action='store_true')
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Do not disable release assertions')
    assert ROOT.is_relative_to((VM.parent/'external-data').resolve()) and Path.cwd()==VM
    folder = ROOT/'demo-stage'
    folder.mkdir(exist_ok=True)
    assert folder.resolve()==folder
    work = Path(mkdtemp(prefix='two-hop-',dir=folder))
    print('Local checks',work,file=sys.stderr)
    # Chromium's singleton socket has a short Unix path limit on Linux.
    # Keep profiles in the private staging directory through a short fd path.
    fd = os.open(work,os.O_DIRECTORY)
    scratch = Path(f'/proc/{os.getpid()}/fd/{fd}')
    assert scratch.resolve(strict=True)==work
    os.environ.update(CUDA_VISIBLE_DEVICES='',PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(scratch),WIREVM_SITE='')
    original = check_demo()
    site,receipts = stage(work,args.preview)
    checks = verify(work,site,receipts,original)
    write(site/'combined.json',dict(base=BASE,preview=args.preview,release=receipts['wireVSS']['release'],
                                    installer=sha256(Path(__file__).read_bytes()).hexdigest(),
                                    promotions=receipts,checks=checks))
    print(site)


if __name__=='__main__':
    main()
