"""Score possible locations. Only this diagnostic has access to the expected value."""
from collections import Counter
from pathlib import Path
import json
import os

from menu_audit import HERE, OUT, REVISION, load, source, read, sha
from wirevm.tools.argument_sources import Sources, VOC, cardinals, stance, LANGUAGE
from wirevm.tools.discourse import surface
from wirevm.tools.value_frames import spans

ORDER = ('answer','summary','number_word','prior_result','prior_parameter','user_text',
         'system_text','default','boolean_mention','unlocated')


def same(text,value):
    needle = surface(value)
    words = surface(text)
    return (bool(needle) and any(words[i:i+len(needle)]==needle for i in range(len(words)))) or any(
            v==value for _,_,v in spans(words,2019))


def trace(src,prefix,method,k,value):
    service = method[0]
    bool_role = (service,k) in src.keys
    flags = set()
    if src.defaults[method].get(k)==value:
        flags.add('default')
    if bool_role:
        match = src.polarity(prefix,service,k)
        if match:
            flags.add(match.kind if match.value==value else 'mismatch')
        if any(src.exchanges(prefix,service,k)):
            flags.add('boolean_mention')
    for j,(text,sop,call) in enumerate(prefix):
        if call:
            for label,rows in [('prior_result',call[2]),('prior_parameter',[call[1]])]:
                for row in rows:
                    # Same-role only for generic Booleans and small numbers.
                    if any(v==value and (key==k or not (bool_role or value.isdigit())) for key,v in row.items()):
                        flags.add(label)
        if bool_role:
            continue
        words = surface(text)
        if any(num==value for _,_,num in cardinals(words)):
            flags.add('number_word')
        if same(text,value):
            flags.add('user_text' if j%2==0 else 'system_text')
            if j==len(prefix)-2 and (VOC['confirm'].intersection(words) or stance(surface(prefix[-1][0])) is True):
                flags.add('summary')
    main = next((key for key in ORDER if key in flags),'unlocated')
    return main,flags


def report(split):
    table = load(HERE/(split+'.json'))
    schema,ds = source(split)
    syntax,info = read(ds)
    assert info==table['inputs']
    d = dict(ds)
    src = Sources(schema)
    raw = (OUT/(split+'-support.json')).read_bytes()
    assert sha(raw)==table['sha256']
    selected = load(Path(os.environ['U'])/(split+'.json'))
    assert sha((Path(os.environ['U'])/(split+'.json')).read_bytes())==load(REVISION/'frozen.json')['held'][split]['sha256']
    predicted = {tuple(r['key']):r for r in selected}
    data = {}
    for version,j in [('original',2),('current',3)]:
        fields = {k:dict(primary=Counter(),overlap=Counter(),single_blocker=0,only_error=0)
                  for k in table[version]['fields']}
        for row in json.loads(raw):
            n,i = row[:2]
            turns = d[n]
            method,target,_ = turns[i+1][1]
            prefix = [(t,syntax[t],obs) for t,obs in turns[:i+1]]
            missing = [k for k,v in row[j].items() if v!='field']
            choice = predicted.get((n,i))
            correct = choice and list(method)==choice['method']
            for k in missing:
                main,flags = trace(src,prefix,method,k,target[k])
                item = fields[k]
                item['primary'][main]+=1
                item['overlap'].update(sorted(flags))
                if correct and len(missing)==1:
                    item['single_blocker']+=1
                    if dict(choice['free']['values'],**{k:target[k]})==target:
                        item['only_error']+=1
        for k,item in fields.items():
            assert sum(item['primary'].values())==table[version]['fields'][k]
        data[version] = fields
    return data


if __name__=='__main__':
    info = dict(language=sha(LANGUAGE.read_bytes()),order=ORDER)
    for split in ('test','dev'):
        info[split] = report(split)
        for k,item in list(info[split]['original'].items())[:15]:
            cur = info[split]['current'].get(k,{})
            print(k, *[item['primary'][f] for f in ORDER],cur.get('single_blocker',0),cur.get('only_error',0))
    (HERE/'sources.json').write_text(json.dumps(info,indent=2)+'\n')
