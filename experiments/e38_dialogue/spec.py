"""Inputs and independently defined labels for memory and social contrasts."""
import csv,itertools,random,json
from pathlib import Path
from mine import base,root

attributes={
    'name': 'Nina Oscar Alice Theo Ella Lucas Marcus Luca Felix Ben Eric Isabel Sam Amelia Victor John Arthur Emma Lily Adam Adrian Sophia Diana Jack Lucy Tony Zoe Julian',
    'dog': 'Rex Nala Lucky Toby Bruno Spot Buddy Cooper Bailey Milo Penny Max Molly Daisy Bella Charlie Rocky Ruby Apollo Leo Jack Oliver Luna Willow',
    'city': 'Paris Rome London Chicago Berlin Madrid Boston Toronto Dallas Sydney Venice Tokyo Detroit Milan Lisbon Denver Vienna Atlanta Prague Oslo Athens Dublin Seoul Cairo',
    'hobby': 'chess music golf tennis soccer football cycling dancing swimming running writing gardening photography painting cooking fishing reading hiking volleyball basketball bowling yoga camping baseball',
    'cat': 'Loki Pepper Smokey Misty Midnight Tiger Ginger Shadow Simba Jasper Poppy Tilly George Missy Charlie Coco Bear Angel Ivy Eddie Stella Harley',
}
values={k:v.split() for k,v in attributes.items()}
notes=['{p} {field} is {v}.','Actually, {pl} {field} is {v}.','Well, {pl} {field} is {v}.',
       'By the way, {pl} {field} is {v}.']
asks=['What is {pl} {field}?','Do you remember {pl} {field}?','What was {pl} {field}?',
      'Do you know {pl} {field}?','Can you tell me {pl} {field}?']
prompts={
    'greeting':['Hi!', 'Hello.', 'Hey!', 'Good morning.', 'Hi there!', 'Hello there!', 'Hey there.', 'Good afternoon!'],
    'thanks':['Thanks!', 'Thank you.', 'Thanks a lot!', 'Thank you so much!', 'Many thanks.', 'Thank you very much.', 'Thanks for that!', 'I appreciate it.'],
    'leave':['Goodbye!', 'Bye.', 'See you!', 'Bye for now.', 'See you later!', 'Good night!', 'See you soon!', 'I have to go now.'],
    'positive':['I won!', 'I got promoted!', 'I passed!', 'I am delighted.', 'I feel great.', 'I am happy.', 'I succeeded!', 'I feel fantastic!'],
    'negative':['I am sad.', 'I feel terrible.', 'I lost my job.', 'I failed.', 'I am miserable.', 'I got fired.', 'I am upset.', 'I feel awful.'],
    'clarify':['What about it?', 'That one.', 'Which one?', 'And that?', 'What about them?', 'Him.', 'And her?', 'Do that again.'],
    'scope':['Can you book my flight?', 'Pay my bill.', 'Send an email.', 'What is the weather?', 'Call a taxi.', 'Buy me a ticket.', 'Order a pizza.', 'Check my bank account.'],
}
owners=['My','Your']

def render(template,p,field,v=''):
    return template.format(p=p,pl=p.lower(),field=field,v=v)

def phrases():
    ranked=json.loads((base/'frequent.json').read_text())
    with (root/'labels.csv').open() as f:
        return {r['group']:[ranked[int(i)][0] for i in r['indices'].split()] for r in csv.DictReader(f)}

def inputs():
    for p,k in itertools.product(owners,values):
        for v in values[k]:
            for t in notes:
                yield render(t,p,k,v)
            yield v+'.'
        for t in asks:
            yield render(t,p,k)
    for group in list(phrases().values())+list(prompts.values()):
        yield from group


def scenarios(split,n):
    """Each pair of questions is evaluated against the same independent assignment ledger."""
    rng=random.Random('e38-1-'+split)
    held={v for vs in values.values() for v in vs[-5:]}
    seen=set()
    while len(seen)<n:
        k=rng.choice(list(values) if split=='combination' else list(values)[:-1])
        if split=='combination':
            k='cat'
        pool=[v for v in values[k] if (v in held)==(split=='value')]
        a,b,c=rng.sample(pool,3)
        idx=len(seen)
        people=list(owners)
        rng.shuffle(people)
        assignments=dict(zip(people,[a,b]))
        facts=[]
        note_choices=notes[-1:] if split=='wording' else notes[:3]
        for person in people:
            facts.append((render(rng.choice(note_choices),person,k,assignments[person]),
                          'confirm',('user' if person=='My' else 'assistant',k,assignments[person])))
        if idx%2:
            who=rng.choice(people)
            assignments[who]=c
            facts.append((render(notes[1],who,k,c),'confirm',('user' if who=='My' else 'assistant',k,c)))
        if split=='long':
            for i in range(12):
                other=rng.choice([h for h in values if h!=k])
                who=rng.choice(people)
                v=rng.choice(values[other])
                facts.append((render(notes[0],who,other,v),'confirm',('user' if who=='My' else 'assistant',other,v)))
        template=rng.choice(asks[3:] if split=='wording' else asks[:3])
        questions=[(render(template,who,k),assignments[who]+'.',None) for who in owners]
        signature=tuple(t for t,_,_ in facts+questions)
        if signature in seen:
            continue
        seen.add(signature)
        yield facts,questions
