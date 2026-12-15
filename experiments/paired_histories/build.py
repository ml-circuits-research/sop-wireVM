"""Build the panel without any model output. Keep raw speech in external storage."""
from collections import Counter,defaultdict
import json
import os
from pathlib import Path
import re

from prefixes import SPLITS, sha, source, timeline, READER
from wirevm.reading import Readings

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['PAIRDATA'])
PLAN = sha((HERE/'protocol.md').read_bytes())


def load(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    raw = json.dumps(obj,separators=(',',':'),ensure_ascii=False).encode()
    path.write_bytes(raw)
    return sha(raw)


def rename(v):
    bits = int(sha(('symbol:'+v).encode()),16)
    letters = []
    for i,ch in enumerate(v):
        if ch==' ':
            letters.append(ch)
        else:
            alphabet = 'aeiou' if i%2 else 'bcdfghjklmnpqrstvwxyz'
            bits,index = divmod(bits,len(alphabet))
            c = alphabet[index]
            letters.append(c.upper() if ch.isupper() else c)
    return ''.join(letters)


def change(mapping,old,new):
    return {k:(new if v==old else v) for k,v in mapping.items()}


def transform(prefix,old,new):
    names = re.compile(r'(?<!\w)'+re.escape(old)+r'(?!\w)')
    out = []
    for text,call in prefix:
        if call:
            m,args,rows = call
            call = (m,change(args,old,new),[change(r,old,new) for r in rows])
        out.append((names.sub(new,text),call))
    return out


def valid(prefix,old,new):
    a,b = old.casefold(),new.casefold()
    if a==b:
        return False
    mentions = []
    pattern = re.compile(r'(?<!\w)'+re.escape(old)+r'(?!\w)')
    for j,(text,call) in enumerate(prefix):
        if b in text.casefold():
            return False
        if a in text.casefold():
            if j>=len(prefix)-2 or a in pattern.sub('',text).casefold():
                return False
            mentions.append(j)
        if call:
            for row in (call[1],*call[2]):
                for v in row.values():
                    if b in v.casefold() or (a in v.casefold() and (old!=v or j>=len(prefix)-2)):
                        return False
    return bool(mentions)


def possible(prefix,slots):
    names = defaultdict(set)
    for _,call in prefix[:-2]:
        if call:
            (s,_),args,rows = call
            for j,r in enumerate((args,*rows)):
                for k,v in r.items():
                    if (s,k) in slots and len(v.replace(' ',''))>=4 and re.fullmatch('[A-Z][a-zA-Z]*( [A-Za-z]+)*',v):
                        names[v].add('arg' if j==0 else 'result')
    for v,where in sorted(names.items()):
        alias = rename(v)
        if valid(prefix,v,alias):
            yield v,alias,sorted(where)


def identifier(*keys):
    return sha(json.dumps(keys,sort_keys=True).encode())


def natural(groups):
    taken = set()
    pairs = []
    for k in sorted(groups,key=identifier):
        pool = sorted(groups[k],key=lambda t:identifier(t[:2]))
        while pool:
            n,i,args = pool.pop()
            if n in taken:
                continue
            for m,j,other in pool:
                if m!=n and m not in taken and args!=other:
                    taken.update((m,n))
                    pairs.append(((n,i),(m,j)))
                    break
    return pairs


def panel(split):
    schema,rows = source(split)
    slots = {(s['service_name'],k['name']) for s in schema for k in s['slots'] if not k['is_categorical']}
    natural_groups = defaultdict(list)
    selected,ds = [],dict(rows)
    counts = Counter()
    for n,turns in rows:
        eligible = defaultdict(list)
        for i,(_,prev),u,anchor in timeline(turns):
            if not anchor:
                continue
            call = turns[i+1][1]
            if call:
                if call[0][0]!=anchor[0]:
                    continue
                natural_groups[anchor,call[0],u].append((n,i,call[1]))
            for v,alias,where in possible(turns[:i+1],slots):
                if call and any(alias.casefold() in x.casefold() or
                                (v.casefold() in x.casefold() and x!=v) for x in call[1].values()):
                    continue
                kind = ('none' if not call else 'dependent' if v in call[1].values() else 'independent')
                counts[kind]+=1
                eligible[kind].append((identifier(n,i,v),i,v,alias,where))
        for kind in sorted(eligible):
            _,i,v,alias,where = min(eligible[kind])
            selected.append(dict(kind=kind,left=(n,i),old=v,new=alias,origins=where))
    for a,b in natural(natural_groups):
        selected.append(dict(kind='natural',left=a,right=b))
    digest = write(OUT/(split+'-panel.json'),selected)
    counts = dict(candidates=counts,selected=Counter(p['kind'] for p in selected),sha256=digest)
    runs = list(inputs(ds,selected))
    counts['identical_preceding_text'] = sum(p['kind']=='natural' and left[-2][0]==right[-2][0]
                                            for p,(left,right) in zip(selected,runs,strict=True))
    print(split,counts,flush=True)
    return counts,{text for twins in runs for prefix in twins for text,_ in prefix}


def inputs(dialogues,records):
    for item in records:
        n,i = item['left']
        original = dialogues[n][:i+1]
        if item['kind']=='natural':
            m,j = item['right']
            other = dialogues[m][:j+1]
            assert m!=n and original[-1]==other[-1]
        else:
            other = transform(original,item['old'],item['new'])
            assert original!=other and original[-2:]==other[-2:]
            assert transform(other,item['new'],item['old'])==original
        yield original,other


def reading_digest(texts,syntax):
    return sha(json.dumps([(t,syntax[t]) for t in sorted(texts)]).encode())


if __name__=='__main__':
    record = dict(protocol=PLAN,splits={})
    texts = set()
    for split in SPLITS[1:]:
        info,seen = panel(split)
        record['splits'][split] = info
        texts.update(seen)
    reader = Readings('rvss')
    assert reader.cache_key==READER
    print('unique',len(texts),'new',len(texts-reader.known.keys()),flush=True)
    reader.read(sorted(texts),jobs=14,chunk=700)
    record.update(reader=READER,surfaces=len(texts),unreadable=sum(not reader.known[t] for t in texts),
                  readings=reading_digest(texts,reader.known))
    (HERE/'panel.json').write_text(json.dumps(record,indent=2)+'\n')
