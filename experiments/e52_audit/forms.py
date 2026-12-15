"""Select event questions from recurring SODA graphs. Certify source and rendered circuits."""
import csv,io,json,re,subprocess
from collections import Counter
from questions import ROOT,WORK
from wirevm import decode_nl,parse
from wirevm.converse import open_chat

# Deictic subjects only. Keep a distinct tense and predicate license per pattern.
def license_form(r):
    wh=r['word']
    words=re.findall('[a-z]+',r['text'].lower())
    if 'form=interrogative' not in r['shape'] or 'subject=' not in r['shape']:
        return
    if wh=='what':
        if 'next' not in words or 'happened' not in words:
            return
        wh='next'
    if set(words)-set('what where when why how did is are was do does will it that this things you go happen happened next going be start started like work out come s'.split()):
        return
    if not {'it','that','this','things'}.intersection(words) and wh!='next':
        return
    if 'you' in words or 'work' in words and 'out' not in words:
        return
    if wh=='why' and 'happen' in words:
        return
    if wh=='how' and not {'go','going','was','happen','out'}.intersection(words):
        return
    if wh=='where' and not {'was','happen','is'}.intersection(words):
        return
    if 'was' in words or 'did' in words or 'happened' in words:
        tense='past'
    elif 'will' in words:
        tense='future'
    elif wh=='why':
        tense='any'
    else:
        tense='present'
    return 'event-'+wh,tense


def run():
    b=open_chat(strategy='toolVSS')
    net=decode_nl.load(io.BytesIO(b.surfaces.decoder))
    selected={}
    for row in csv.DictReader((WORK/'question-forms.csv').open()):
        key=license_form(row)
        if key:
            selected.setdefault((*key,row['shape']),row)
    candidates=[(act,tense,row['text'],row['uid'],row['shape'],row['count'],
                 row['module'],row['turn'],row['sentence']) for (act,tense,_),row in selected.items()]
    for r in csv.DictReader(open('worlds/dialogue/persona.csv')):
        candidates.append(('self-'+r['field'],'any',r['utterance'],'persona:'+r['field'],'','','','',''))
    texts=[r[2] for r in candidates]
    sops=b.reader.read(texts,jobs=4,chunk=8)
    report=Counter()
    checks=[]
    with (ROOT/'forms.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['group','tense','text','uid','shape','count','module','turn','sentence','circuits'])
        for item,sop in zip(candidates,sops,strict=True):
            act,tense,t=item[:3]
            if not sop or net.decode(sop)[0].rstrip('!.?')!=t.rstrip('!.?') or b.reader.read([t])[0]!=sop:
                print('reject',t,net.decode(sop)[0] if sop else '',flush=True)
                continue
            checks.append(json.dumps(['out',t,sop])+'\n')
            w.writerow([*item,sop.replace('\n',' ')])
            report[act]+=1
    r=subprocess.run(['node','experiments/e9_text/validate.mjs'],input=''.join(checks),text=True,capture_output=True,check=True)
    print(report,r.stdout[:200])
    (ROOT/'forms.json').write_text(json.dumps(dict(accepted=report,native=json.loads(r.stdout)),indent=2)+'\n')


if __name__=='__main__':
    run()
