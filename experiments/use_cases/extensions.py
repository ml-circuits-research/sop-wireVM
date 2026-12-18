"""Review the frozen supplemental modules independently of training and model scores."""
import csv
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from experiments.bulk.training.generate import digest, read_archive, read
from wirevm.sop import parse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT.parent/'sop-llm-dataset/dataset/assistant'
PARTS = ('train','dev','test')


def check(ok,why):
    if not ok:
        raise ValueError(why)


def write(path,rows):
    with path.open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def count(key,items):
    result={'case':key}
    train={t['text'] for t in items if t['split']=='train'}
    for part in PARTS:
        rows=[t for t in items if t['split']==part]
        result[part]=len(rows)
        result[part+'_sessions']=len({t['session'] for t in rows})
        result[part+'_templates']=len({t['template'] for t in rows})
        result[part+'_texts']=len({t['text'] for t in rows})
        result[part+'_programs']=len({t['ops'] for t in rows})
        result[part+'_worlds']=len({t['before_sha256'] for t in rows})
        if part!='train':
            result[part+'_same_text']=sum(t['text'] in train for t in rows)
    result['example']=next((t['text'] for t in items if t['split']=='train'),'')
    return result


def index(menus,folder):
    base,extended=menus
    ops=extended['ops']
    check(len(set(ops))==95 and len(base['ops'])==66 and ops[:66]==base['ops'],'Wrong profile')
    groups={op:[] for op in ops}
    cases,issues,ledger=[],[],{}
    by_session,by_form={},{}
    for kind,profile in [('bulk',extended),('questions',extended),('multipart',base)]:
        module=folder/('editor-'+kind+'-v1')
        edition=json.loads((module/'edition.json').read_text())
        check(edition['manifest_sha256']==digest((module/'manifest.csv').read_bytes()),'Manifest changed')
        for k in ('schema','menu'):
            check(edition['runtime'][k]==profile[k],kind+' obsolete '+k)
        if kind=='questions':
            patterns={r['family']:r for r in read(ROOT/'experiments/questions/training/scenarios.csv')}
        else:
            where=ROOT/'experiments'/('bulk/training' if kind=='bulk' else kind)
            patterns={r['family']:r for r in read(where/'forms.csv')}
            if kind=="multipart" and list(read(where/"continued.csv")):patterns["continued"]={}
        families={f:[] for f in patterns}
        pauses={n:[] for n in range(4)}
        sessions=defaultdict(list)
        meta=ledger[kind]=dict(manifest=edition['manifest_sha256'],operations=len(profile['ops']),
                               context=Counter(),targets=Counter(),diagnostics=Counter())
        for t in read_archive(module,edition):
            part=t['split']
            check(part in PARTS and t['family'] in patterns,f'Unknown split or case {kind} {part} {t["family"]}')
            if 'example' not in t:
                meta['diagnostics'][part]+=1
                issues.append({k:t.get(k,'') for k in ('source','split','family','phase','error','text','session')})
                continue
            sid=t['session']
            check(part==by_session.setdefault(sid,part),'Session crosses splits')
            check(part==by_form.setdefault((kind,t['template']),part),'Form crosses splits')
            chain=sessions[sid]
            check(len(chain)==int(t['turn']),'Noncontiguous session')
            if chain:check(t['before_sha256']==chain[-1]['after_sha256'],'Disconnected states')
            chain.append(t)
            t['ops']=tuple(w.type for w in parse(t['calls']))
            check(t['ops'] and set(t['ops'])<=set(profile['ops']),'Unknown reference tool')
            if t['example']=='context':
                meta['context'][part]+=1
                continue
            check(t['example']=='target','Bad supervision flag')
            meta['targets'][part]+=1
            families[t['family']].append(t)
            for op in set(t['ops']):groups[op].append(t)
        cases.append(count(kind+'/all',sum(families.values(),[])))
        for family,items in sorted(families.items()):
            cases.append(count(kind+'/'+family,items))
        if kind=='questions':
            for chain in sessions.values():
                plan=patterns[chain[0]['family']]
                pause=int(chain[0]['template'].rsplit('-',1)[1])
                index=len(plan['before'].split())+pause
                check(len(chain)==index+len(plan['after'].split()),'Pause or plan mismatch')
                pauses[pause].append(chain[index])
            for gap,items in pauses.items():cases.append(count('after-detour/'+str(gap),items))
    return cases,[count(op,rows) for op,rows in groups.items()],issues,ledger


def run():
    menus=json.loads(subprocess.check_output(['node',HERE/'menus.mjs'],cwd=ROOT))
    cases,ops,issues,ledger=index(menus,DATA)
    for name,rows in [('extended',cases),('operations',ops),('excluded',issues)]:
        write(HERE/'results'/(name+'.csv'),rows)
    (HERE/'results/extended.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print(len(cases),len(ops),len(issues),'uncovered extensions',
          [r['case'] for r in ops[66:] if not r['train'] or not r['test']])
    for r in cases:
        if r['case'].endswith('/all'):print(r['case'],*(r[k] for k in PARTS))

if __name__=='__main__':run()
