"""Plan from existing training partitions. Count observed syntax separately from annotations."""
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path
import csv,gzip,json,re
from hashlib import sha256

HERE=Path(__file__).resolve().parent
DATA=Path('../sop-llm-dataset/dataset')
WEB=Path('../webmeet-dataset/corpus-annotations/train')
WORD=re.compile(r"[\w'-]+")
HEAD=re.compile(r'\bhead="([^"]+)"')
VERB=re.compile(r'\bverb="([^"]+)"')
POSSESSIVE=re.compile(r'\bdependent="(my|your|our|his|her|their|its)"[^@]*?head="([^"]+)"')
MARKER=re.compile(r'\bmarker="([^"]+)"')
WH=set('who whose what which where when why how whom'.split())


def inventory(i):
    folder=DATA/f'scale-soda-{i:04d}'
    digest=sha256()
    counts=defaultdict(Counter)
    for file in sorted(folder.glob('part-*.csv.gz')):
        data=gzip.decompress(file.read_bytes())
        digest.update(data)
        for r in csv.DictReader(data.decode().splitlines()):
            if r['split']!='train':continue
            sop=r['sop'].casefold()
            c=counts['syntax']
            c['rows']+=1
            c['multiple_clauses']+=sop.count('syntax.clause ')>=2
            c['relation']+='syntax.relation ' in sop
            if 'form=interrogative' in sop:
                c['interrogative']+=1
                first=next((w for w in WORD.findall(r['text'].casefold()) if w in WH),'other')
                counts['question_cue'][first]+=1
            if 'form=fragment' in sop:c['fragment']+=1
            uses=POSSESSIVE.findall(sop)
            if uses:
                c['possessive']+=1
                counts['possessed_head'].update(h for _,h in uses)
            counts['marker'].update(MARKER.findall(sop))
            counts['verb'].update(VERB.findall(sop))
            counts['head'].update(HEAD.findall(sop))
    return counts,digest.hexdigest()


def annotations(folder):
    stats=Counter()
    kinds=Counter()
    slots=Counter()
    for path in sorted(folder.glob('*.csv')):
        for r in csv.DictReader(path.open()):
            if r['split']!='train':continue
            stats['rows']+=1
            kinds.update(set(json.loads(r['goal_types'] or '[]')))
            roles=set(v['role'] for v in json.loads(r['roles'] or '[]'))
            slots.update(roles)
            if roles:stats['with_roles']+=1
            if json.loads(r['refs'] or '[]'):stats['with_refs']+=1
    return dict(counts=stats,types=kinds,roles=slots)


if __name__=='__main__':
    aggregate=defaultdict(Counter)
    checksums=[]
    with Pool(10) as p:
        for counts,key in p.imap(inventory,range(120)):
            checksums.append(key)
            for kind,tally in counts.items():aggregate[kind].update(tally)
    print(aggregate['syntax'],flush=True)
    annotated={}
    with Pool(6) as p:
        paths=sorted(f for f in WEB.iterdir() if f.is_dir())
        for f,info in zip(paths,p.imap(annotations,paths)):
            annotated[f.name]=info
    out={'syntax_sources_sha256':sha256(''.join(checksums).encode()).hexdigest(),
         'soda_training':{k:dict(v.most_common(60)) for k,v in aggregate.items()},
         'annotated_training':annotated}
    (HERE/'inventory.json').write_text(json.dumps(out,indent=2)+'\n')
