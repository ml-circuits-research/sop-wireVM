"""Re-read empty, unreviewed batches from saved responses. No new provider calls."""
from codraw_style import inspiration, ngrams, ROOT
from writers import HOME, content, parse_lines, valid, read, save, groups, re
from diversity import core
from collections import Counter
import json


def recover():
    assert parse_lines('1|Alpha\n1|Beta\n2|Gamma',2)==[['Alpha','Beta'],['Gamma']]
    assert parse_lines('1|a\n2|b\n1|c',2)==[[],['b']]
    assert parse_lines('1|one|two\n2|three',2)==[['one','two'],['three']]
    human=dict(inspiration())
    taken={core(r['text']) for r in groups()}
    for p in (ROOT/'proposals').glob('*.gz'):
        for r in read(p)['rows']:taken.update(map(core,r['text']))
    for folder in [ROOT/'proposals',HOME/'candidates',HOME/'framing',HOME/'framing-next']:
        stats=Counter()
        for p in sorted(folder.glob('*.gz')):
            batch=read(p)
            rows=batch['rows']
            if any(r['text'] for r in rows):continue
            if any((d/p.name).exists() for d in (HOME/'checked',HOME/'unresolved',HOME/'frame-failed',ROOT/'reviews')):continue
            stats['empty']+=1
            x=read(HOME/'raw'/batch['engine']/(batch['raw']+'.json.gz'))
            assert x['id']==batch['raw']
            prompt=x['request']['messages'][0]['content']
            lines=prompt.splitlines()[-len(rows):]
            if len(lines)!=len(rows):continue
            inputs=[json.loads(line.split(' ',1)[1]) for line in lines]
            assert all((v if isinstance(v,str) else v[0])==r['original'] for v,r in zip(inputs,rows))
            answers=parse_lines(content(x),len(rows))
            if x['response']['choices'][0].get('finish_reason')=='length':
                for a in reversed(answers):
                    if a:a.pop();break
            inspired=folder==ROOT/'proposals'
            if inspired:ban=set().union(*(ngrams(t) for k in batch['inspiration'] for t in human[k]))
            for r,variants,inp in zip(rows,answers,inputs,strict=True):
                spec={'text':r['original']}
                if isinstance(inp,list) and len(inp)==2:spec['avoid']=inp[1]
                seen={core(t) for t in [r['original'],*(inp[-1] if isinstance(inp,list) else [])]}
                for text in valid(spec,variants):
                    sig=core(text)
                    if not sig or sig in seen or re.search(r'(?i)\b(?:draw-|dialog-|tool\.)',text):continue
                    if inspired:
                        if sig in taken or ngrams(text)&ban:continue
                        taken.add(sig)
                    seen.add(sig)
                    r['text'].append(text)
                    stats['suggestions']+=1
            if any(r['text'] for r in rows):
                stats['recovered']+=1
                save(p,batch)
        print(folder.name,stats)


if __name__=='__main__':recover()
