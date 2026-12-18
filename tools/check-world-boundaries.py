"""Check declared reuse against every imported module, including unused worlds."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from wirevm.sop import parse


def check():
    home=ROOT/'schemas/worlds'
    index={r['destination']:r['sha256'] for r in csv.DictReader(
        (home/'MANIFEST.tsv').read_text().splitlines(),delimiter='\t') if r['destination'].endswith('/schema.sop')}
    files={p.relative_to(ROOT).as_posix():p for p in home.glob('*/schema.sop')}
    if files.keys()!=index.keys():raise ValueError('Review added or missing library worlds')
    concepts=defaultdict(set)
    for name,p in files.items():
        if sha256(p.read_bytes()).hexdigest()!=index[name]:raise ValueError('Unreviewed library change '+name)
        module,=[w for w in parse(p.read_text(),variables=True) if w.type=='core.module']
        if module.get('name')!=p.parent.name:raise ValueError(name)
        for key in module.all('exports'):concepts[key].add(module.get('name'))
    editor=ROOT/'worlds/editor'
    ownership(home,editor,index)
    conflicts={}
    for row in parse((editor/'modules.sop').read_text()):
        for t in row.all('exports'):
            base=t.rsplit('.',1)[-1]
            if base in concepts:conflicts[t]=sorted(concepts[base])
    reviewed=json.loads((editor/'library-review.json').read_text())
    if conflicts!={k:v['modules'] for k,v in reviewed.items() if v['decision'].strip()}:
        raise ValueError('Review the overlap of editor and library exports '+str(conflicts))
    print(len(files),'library modules,',len(concepts),'export names,',len(conflicts),'reviewed overlaps')



def ownership(home,editor,index):
    owners={t:w.get('name') for w in parse((editor/'modules.sop').read_text()) for t in w.all('exports')}
    for modules in (ROOT/'worlds').glob('*/modules.sop'):
        if modules.parent==editor:continue
        for module in parse(modules.read_text()):
            if module.type!='core.module' or module.get('name')!=modules.parent.name:
                raise ValueError('Unexpected extension owner '+str(modules))
            for t in module.all('exports'):
                if t in owners:raise ValueError('Repeated extension '+t)
                owners[t]=module.get('name')
    extensions={m.parent.name for m in (ROOT/'worlds').glob('*/modules.sop') if m.parent!=editor}
    profile_paths={}
    for modules in editor.glob('*/modules.sop'):
        name=modules.parent.name
        decisions=json.loads((modules.parent/'families.json').read_text())
        row,=parse(modules.read_text())
        owner=row.get('name')
        if row.type!='core.module' or not owner or not row.all('exports'):
            raise ValueError('Invalid profile module '+name)
        for t in row.all('exports'):
            family=t.split('.')[0]
            policy=decisions.get(family) or (family=='tool' and decisions.get(owner))
            if not policy or not policy['purpose'].strip() or not policy['alternatives'].strip() or owner not in policy['owners']:
                raise ValueError('Unreviewed profile family '+t)
            if t in owners:raise ValueError('Repeated profile export '+t)
            owners[t]=owner
            profile_paths[t]=(f'tools/extensions/{name}/ops.sop' if family=='tool'
                              else f'worlds/editor/{name}/profile.sop')
    extra={}
    for row in csv.DictReader((home.parent/'owners.csv').open()):
        for t in row['types'].split():
            if not row['owner'] or t in extra or t in owners:raise ValueError('Duplicate or missing owner '+t)
            extra[t]=row['file']
    found=set()
    for path in home.parent.rglob('*.sop'):
        key=path.relative_to(home.parent).as_posix()
        if key.startswith('teach/') or path.relative_to(ROOT).as_posix() in index:continue
        extension=key.split('/')[1] if key.startswith('worlds/') and key.split('/')[1] in extensions else None
        if not extension and key!='wirevm.sop' and not key.startswith(('worlds/editor/','tools/')):
            raise ValueError('Unregistered schema '+key)
        for wire in parse(path.read_text(),variables=True):
            if wire.type!='core.type':continue
            t=wire.get('of')
            if extension and (owners.get(t)!=extension or not t.startswith(extension+'.')):
                raise ValueError('Wrong extension owner '+t)
            if t in profile_paths or key.startswith('tools/extensions/') or key.startswith('worlds/editor/') and key.count('/')>2:
                if key!=profile_paths.get(t) or (wire.get('extends')=='tool.call')!=key.startswith('tools/'):
                    raise ValueError('Misplaced profile type '+t)
            elif key.startswith('tools/') and '/' in key[6:]:
                if not t.startswith('tool.') or owners.get(t)!=key.split('/')[1] or wire.get('extends')!='tool.call':
                    raise ValueError('Invalid extension tool '+t)
            if t in found or (t not in owners and extra.get(t)!=key):
                raise ValueError('Undeclared or duplicate live owner '+t)
            found.add(t)
    missing=({t for t,m in owners.items() if m in extensions}|profile_paths.keys())-found
    if missing:raise ValueError('Undeclared extension exports '+str(missing))
    if extra.keys()-found:raise ValueError('Stale owner declaration')
    statuses={}
    for line in (home/'README.md').read_text().splitlines():
        if line.startswith('| [`'):
            name=line.split('`')[1]
            state=line.split('|')[2].strip()
            if state not in ('Used','Candidate','Old engine') or name in statuses:
                raise ValueError('Unreviewed module '+name)
            if name.startswith(('w.lang.','w.reader.','w.request')) and state!='Old engine':
                raise ValueError('Editor must not import the old reader')
            statuses[name]=state
    if set(statuses)!={Path(name).parent.name for name in index}:raise ValueError('Missing disposition')
    if {k for k,v in statuses.items() if v=='Used'}!={'k.colours','k.words'}:raise ValueError('Review active data imports')


if __name__=='__main__':check()
