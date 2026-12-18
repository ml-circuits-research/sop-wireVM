"""Compare the two prespecified endpoints on the existing reviewed Sol panel."""
import json
import os
from pathlib import Path
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from admission import Cohort, key, read, require, sha, tags
from evaluate_transfer import public_keys, evaluate, save
from intervals import summarize

ROOT = Path(os.environ['WORKDIR'])
PANEL = Path(os.environ['PANEL'])
TAGS = Path(os.environ['TAGS'])


def model_at(model, arm):
    folder = ROOT/'runs'/model/arm/'5'
    record = read(folder/'training.json')
    path = folder/'model.zip'
    dataset = sha(Path(os.environ['R']).parent/'compare/typed/menu.json')
    with zipfile.ZipFile(path) as z:
        info = json.loads(z.read('manifest.json'))
    require(record['spec']['arm']==arm and info['mode']==record['model']==model
            and info['variant']==record['variant']=='twice' and info['dataset']==dataset
            and record['archive']==sha(path),'Archive mismatch')
    return dict(variant='twice',dataset=dataset,path=str(path),sha256=record['archive']), record


def run(model, steps=False, growth=False, referents=False, returns=False, language=False):
    require(sum((steps,growth,referents,returns,language))<=1,'Choose one comparison')
    comparison = 'referents' if referents else 'growth' if growth else ''
    replay = steps or bool(comparison)
    require(model in ('toolVSS','wireVSS'), 'Wrong architecture')
    panel = Cohort(PANEL, Path('../sop-llm-dataset'), transfer=True)
    labels = tags(TAGS,panel.report)
    keys = public_keys(panel.groups)
    targets = {}
    extra = read(ROOT/'multi-train.json')
    sessions = {g[-1]['session'] for g in extra}
    norm = lambda row:' '.join(row['text'].casefold().split())
    extra_texts = {norm(g[-1]) for g in extra}
    setup_texts = {norm(row) for g in extra for row in g[:-1]}
    require(len(sessions)==436 and not sessions.intersection(s for s,t in panel.original.values()),
            'Shared multipart session')
    matched = setup_matched = 0
    for row in panel.targets():
        idx = key(row)
        sid, turn = panel.original[idx]
        matched += norm(row) in extra_texts
        setup_matched += norm(row) in setup_texts
        targets[idx] = dict(session=sid,turn=turn,categories=labels[(sid,turn)])
    require(len(targets)==len({keys[k] for k in targets})==515 and
            len({r['session'] for r in targets.values()})==152, 'Panel changed')
    previous = ROOT/(('transfer-steps-' if comparison else 'transfer-')+model)
    out = ROOT/('transfer-'+comparison+'-'+model) if comparison else ROOT/('transfer-steps-'+model) if steps else previous
    if returns:out=ROOT/('transfer-returns-'+model)
    if language:out=ROOT/('transfer-language-'+model)
    admission = dict(panel=panel.metadata,tags=sha(TAGS),
                     multipart=sha(ROOT/'multi-train.json'),matching_multipart_text=matched)
    arms = ('steps',comparison) if comparison else ('retained','steps') if steps else ('original','retained')
    if returns or language:
        arms=('single-language','joint-language') if language else ('short-returns','mixed-returns')
        admission['matching_setup_text']=setup_matched
        with (ROOT/'detours/sources.jsonl').open() as f:
            related=set()
            for record in map(json.loads,f):
                for i in (0,record['point']):
                    related.add(norm(record['group'][i]))
        import csv,gzip
        boards=Path('../sop-llm-dataset/dataset/assistant/editor-board-histories-v1/edits.csv.gz')
        edits=(ROOT/'boards-v1/edits.jsonl').read_bytes().splitlines()
        with gzip.open(boards,'rt') as f:
            for row in csv.DictReader(f):
                if int(row['wires'])>100:related.add(norm(json.loads(edits[int(row['donor'])])))
        if language:
            from language_bank import inputs
            for text in inputs():
                record=json.loads(text)
                for t in record['items'].values():
                    require(t['session'] not in {s for s,_ in panel.original.values()},'Shared source')
                    related.add(norm(t))
        admission['matching_added_text']=sum(norm(row) in related for row in panel.targets())
    trials = [model_at(model,arm) for arm in arms]
    a,b = [t[1] for t in trials]
    require(a['spec']['base']==b['spec']['base'] and
            all(a[k]==b[k] for k in ('initial','initial_steps','turns','order','updates')),
            'Runs are not paired')
    if replay:
        if comparison:
            admission['matching_setup_text'] = setup_matched
        prior = read(Path(__file__).parent/'results'/(previous.name+'.json'))
        require(prior['admission']==json.loads(json.dumps(admission)) and
                prior['models']['candidate']['archive']==a['archive'] and
                prior['turns_sha256']==sha(previous/'turns.json'), 'Unmatched earlier evaluation')
        indexed = {key(r):r for r in read(previous/'turns.json')}
        require(len(indexed)==len(targets), 'Earlier coverage differs')
        for result in targets.values():
            old = indexed[key(result)]
            require(result['categories']==old['categories'],'Review labels changed')
            for condition in ('own','restored'):
                result['base_'+condition] = old['candidate_'+condition]
        admission['matching_setup_text'] = setup_matched
    meta = {}
    for name,(trial,record) in zip(('base','candidate'),trials,strict=True):
        meta[name] = dict(model=model,arm=record['spec']['arm'],archive=record['archive'])
        if replay and name=='base':
            continue
        # Distribute only whole sessions. No prediction crosses the group boundary.
        def shard(groups):
            subset = {key(row):keys[key(row)] for g in groups for row in g}
            evaluate(SimpleNamespace(groups=groups),subset,targets,trial,name)
        workers = 4 if replay or returns or language else 1
        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(shard, [panel.groups[i::workers] for i in range(workers)]))
    verdicts = list(targets.values())
    out.mkdir(exist_ok=False)
    save(out/'admission.json',admission)
    save(out/'turns.json',verdicts)
    save(out/'scores.json',dict(models=meta,admission=read(out/'admission.json'),
         turns_sha256=sha(out/'turns.json'),bootstrap=dict(seed=731,draws=5000,unit='session'),
         strict=summarize(verdicts)))


if __name__=='__main__':
    run(sys.argv[1], '--steps' in sys.argv, '--growth' in sys.argv, '--referents' in sys.argv, '--returns' in sys.argv, '--language' in sys.argv)
