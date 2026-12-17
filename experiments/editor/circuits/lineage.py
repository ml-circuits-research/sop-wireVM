"""Capture the release inputs when a checkpoint is selected and verify them at packaging."""
import json
from hashlib import sha256
from pathlib import Path
from shared import HERE,specification,fingerprint,WORK,require_fit_checks


def lineage(mode,epochs,epoch):
    spec=specification()
    if not 1<=epoch<=epochs:raise ValueError('Invalid checkpoint epoch')
    files=['gemma_fit.py','gemma_data.py'] if mode=='toolLLM' else ['wire_fit.py','policies.py','wire_data.py','bind.py']
    return dict(strategy=mode,dataset_revision=spec['revision'],**spec['edition'],dataset=fingerprint(),
                limits=spec['limits'],passes=epochs,selected=epoch,
                trainers={name:sha256((HERE/name).read_bytes()).hexdigest() for name in files})


def attributes(mode,epochs,epoch):
    return dict(dataset=fingerprint(),epoch=str(epoch),
                lineage=json.dumps(lineage(mode,epochs,epoch),sort_keys=True))


def verify(mode,metadata):
    info=json.loads(metadata['lineage'])
    if metadata['dataset']!=fingerprint() or info!=lineage(mode,info['passes'],int(metadata['epoch'])):
        raise ValueError('Checkpoint configuration or source does not match the release')
    return info


def packaged(mode):
    from safetensors import safe_open
    require_fit_checks()
    stem='gemma' if mode=='toolLLM' else mode
    with safe_open(WORK/(stem+'.safetensors'),framework='pt') as f:
        info=verify(mode,f.metadata())
    fit=json.loads((WORK/(stem+'-fit.json')).read_text())
    score=(lambda r:r['dev_nll']) if mode=='toolLLM' else (lambda r:r['dev']['nll'])
    if len(fit)!=info['passes'] or min(fit,key=score)['epoch']!=info['selected']:
        raise ValueError('Incomplete run or unexpected selection')
    return info
