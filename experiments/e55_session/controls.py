"""Test independent source substitutions, non-claims, contradictions and within-turn reference."""
from pathlib import Path
import csv,json
from collections import Counter
from wirevm import VM,serialize
from wirevm.converse import open_chat
from wirevm.tools import chat,dialogue,session,toolvss

ROOT=Path(__file__).parent
Q='What is my name?'
CASES=[
 ('other speaker', [('assistant','My name is Nina.')],[Q],None),
 ('other owner',[('user','Your name is Nina.')],[Q],None),
 ('reported',[('user','My friend says my name is Alice.')],[Q],None),
 ('conditional',[('user','If my name is Ada, call me.')],[Q],None),
 ('modal',[('user','My name might be Ben.')],[Q],None),
 ('hedge',[('user','Maybe my name is Jack.')],[Q],None),
 ('denial',[('user','My name is not Ada.')],[Q],None),
 ('alternative',[('user','Your name is Ada or Bella.')],['What is your name?'],None),
 ('question',[('user','Is my name Ada?')],[Q],None),
 ('retraction',[('user','My name is Ada.'),('user','My name is not Ada.')],[Q],None),
 ('unrelated retraction',[('user','My name is Ada.'),('user','My name is not Nina.')],[Q],'Ada'),
 ('assistant first',[('user','My name is Ada.'),('assistant','My name is Borel.')],[Q],'Ada'),
 ('assistant second',[('user','My name is Ada.'),('assistant','Your name is Borel.')],[Q],'Ada'),
 ('assistant swapped',[('user','My name is Ada.'),('assistant','Your name is Nina.')],[Q],'Ada'),
 ('user swapped',[('user','My name is Nina.'),('assistant','Your name is Borel.')],[Q],'Nina'),
 ('current user',[],['My name is Ada.','Your name is Borel.',Q],'Ada'),
 ('current assistant',[],['My name is Ada.','Your name is Borel.','What is your name?'],'Borel'),
 ('conflict',[],['My name is Ada.','My name is Nina.',Q],None),
 ('correction',[],['My name is Ada.','Actually, my name is Nina.',Q],'Nina'),
 ('multiple words',[('user','My city is New York.')],['What is my city?'],'New York'),
 ('qualified',[('user','Your favorite color is green.')],['What is your favorite color?'],'green'),
 ('different field',[('user','Your favorite color is green.')],['What is your color?'],None),
 ('not an identity',[('user','My dog is sick.')],['What is my dog?'],None),
 ('reset',[],[Q],None)]


def evaluate(reader):
    examples={t for _,prior,now,_ in CASES for t in [*[x for _,x in prior],*now]}
    texts=sorted(examples)
    cache=dict(zip(texts,reader.read(texts,jobs=5,chunk=10)))
    for label,prior,now,target in CASES:
        history={}
        for i,(owner,t) in enumerate(prior):
            for w in dialogue.turn(cache[t],i,owner):
                history[w.id]=w
        current={}
        for i,t in enumerate(now):
            VM(ctxt=current,name='s'+str(i)).remember(cache[t])
        vm=toolvss.begin({},serialize(current.values()),len(prior),history,machine=chat.ChatVM)
        original=list(history)
        match=session.lookup(vm,next(iter(vm.wmem.values()))) or {}
        assert list(history)==original and not vm.trace
        yield label,target,match.get('value'),match.get('status','not applicable'),match.get('turn'),match.get('clause')


if __name__=='__main__':
    reader=open_chat(strategy='toolVSS').reader
    results=list(evaluate(reader))
    with (ROOT/'controls.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['case','target','value','status','turn','clause'])
        w.writerows(results)
    print(len(results),[r for r in results if r[1]!=r[2]])
