"""Author natural language dialogues for transferring literal values. No runtime dependency."""
from pathlib import Path
import json
import random
import os

root=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
r=random.Random(9813)
choice=r.choice
items=set()
words="""pine cedar maple willow wood forest branch leaf vine birch grass rose orchid lily jasmine garden
stream water river valley stone sand star cloud planet hill beach rain summer autumn mist snow ice sky lake
purple yellow orange blue white black green grey brown red pink bronze gold cyan teal navy lime
mouse lion tiger rabbit bear panda dog horse turtle wolf bat bird bee duck chicken fox owl swan kitten fish
cup candle lamp phone table drum fan kettle mirror door hat plate pencil spoon shelf paper chair key sock carpet
chair desk blanket ring watch wall brush shoe boat light rock piano violin bag clock window train bell car cable
quiet open loud smooth tiny fine soft clean sunny warm busy fast empty red cold happy kind hungry little bold free warm
toast cheese juice orange lemon coffee apple olive salt pepper grape cherry peach tea bread milk pizza rice
cookie cake egg salad drink melon fruit pear butter soup potato carrot onion lunch sugar tomato bean mint water
hello thanks goodbye hi yes no welcome stop ready start end now later again next begin back finished today good done
zero one two three four five six seven eight nine ten north east west south left right""".split()
def name():
    return (choice('br cd fr gr ht j kl m n p r s st t v w z'.split())+choice(['a','e','i','o','u','ai'])+choice('d l m n r s t v'.split())+choice(['a','e','i','o','ia','in','en','el','on','an','is','a'])).title()

def code():
    return ''.join(r.choices('ABCDEFGHJKLMNPRSTUVWXYZ',k=2))+str(r.randint(100,999))

def value(kind):
    return choice(words) if kind=='word' else name() if kind=='name' else code()

def varied(s):
    return choice(['','','','','','Please ','Could you ','Can you ','Now ','Just ','This time '])+s

def command(x):
    part=choice(['only ','just ','nothing but ',''])
    obj=choice(['the word ','the value ','','the text ','','the code ']) if x.isupper() else choice(['the word ','the value ','','the text ',''])
    return varied(choice(['say ','give me ','write ','repeat ','reply with ','answer with ','send me ','return ','output '])+part+obj+x)+choice(['.','','. Nothing else.','. No extra words.','. No explanation.'])

def request(k):
    what=choice({'name':['my name','the name','what you call me'],'code':['my code','my reference','that number','the code','the reference'],'word':['the word','my word','that word','the value']}[k])
    return choice(['What was '+what+'?','What is '+what+' now?','Do you remember '+what+'?','Repeat '+what+'.','Which one did I give you?','What did I say?','What should you use now?','What did I ask you to remember?','Can you give me '+what+'?'])+choice(['',' Just '+what+'.',' Nothing else.',' No other words.',' Only that.',' Give it back exactly.'])

for _ in range(3100):
    k=choice(['word','word','word','name','code'])
    a,b=value(k),value(k)
    if a==b:continue
    follow=choice([command(b), 'And now '+b+'.','Now '+b+' instead.','Do it again with '+b+'.','Same for '+b+'.','This time use '+b+'.'])
    items.add((command(a),a,follow,b))
for _ in range(3200):
    k=choice(['code','name','word'])
    a,b=value(k),value(k)
    if a==b:continue
    start=choice(dict(
        name=['My name is ','Please call me ','You can call me ','I go by ','Everybody calls me '],
        code=['My code is ','The ticket number is ','Keep this reference in mind. ','Please remember my reference ','Remember the number ','The booking code is '],
        word=['Remember the word ','My word is ','Please remember ','Keep this word in mind. ','The word I chose is ']
    )[k])+a+'.'
    change=choice(['Use '+b+' instead.','Sorry. I meant '+b+'.','Actually it is '+b+'.','Change it to '+b+'.','From now on use '+b+'.','Let us go with '+b+'.','No, it should be '+b+'.'])
    ack='Nice to meet you!' if k=='name' else 'I will remember it in this chat.'
    seq=(start,ack,request(k),a,change,'I will use the new '+k+'.',request(k),b)
    items.add(seq if r.random()<.7 else seq[:4])
for _ in range(2500):
    k=choice(['word','word','name','code'])
    a,b=value(k),value(k)
    if a==b:continue
    j=r.randrange(2)
    ords=('first',choice(['last','second']))
    both=a+' and '+b
    obj=choice(['word','one','item','value'])
    start=choice(['From '+both+', give me the '+ords[j]+' '+obj+'.','Choose the '+ords[j]+' of '+both+'.',
        'I have '+both+'. Give me the '+ords[j]+' '+obj+'.','Pick the '+ords[j]+' '+obj+' from '+both+'.',
        'Which comes '+ords[j]+' in '+both+'?'])+choice(['',' Nothing else.',' One word only.'])
    items.add((start,(a,b)[j],choice(['Now the ','And the ','Give me the ','This time just the '])+ords[1-j]+' '+obj+'.',(a,b)[1-j]))
with (root/'practice-values.jsonl').open('w') as f:
    for texts in sorted(items):
        f.write(json.dumps(dict(turns=[dict(role=('user','assistant')[j%2],text=t) for j,t in enumerate(texts)]))+'\n')
print(len(items))
