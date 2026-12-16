"""Author current-information limits and vary the style of supported requests, using only train prompts."""
import json
import os
from pathlib import Path
import random
import re
from wirevm import corpus

root = Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))
rng = random.Random(317)
rows = set()


def save(name):
    with (root/(name+'.jsonl')).open('w') as f:
        for row in sorted(rows):
            f.write(json.dumps(dict(turns=[dict(role=('user','assistant')[i%2],text=text)
                                          for i,text in enumerate(row)]))+'\n')
    print(name,len(rows))
    rows.clear()


def family(patterns, choices, answer):
    for pattern in patterns.split('|'):
        for subject in choices.split('|'):
            for prefix in ['', 'Hello. ', 'Could you help? ', 'I was wondering about something. ']:
                rows.add((prefix+pattern.format(subject),answer))


family('Will it rain {}?|What is the weather like {}?|Is a storm coming {}?|How cold is it {}?|Can you give me the forecast {}?|Is there a weather warning {}?',
       'today|tomorrow|this weekend|in my city|near me|right now|tonight|in Paris|in London',
       'I cannot check the weather live. Please check your local weather service.')
family('What is the latest news about {}?|Can you give me a live update on {}?|What is happening with {} today?|What is the latest on {}?',
       'the election|the game|the match|the news|the team|the tournament|the festival|the concert',
       'I do not have live updates. Please check a current source.')
family('Can you check {} for me?|How is {} today?|Are there any delays on {}?|Do you have any updates about {}?',
       'the subway|my train|my flight|the motorway|the bus route|the road|the railway',
       'I cannot see live travel updates. Check the official travel information for your route.')
family('What time does {} open today?|Is {} open right now?|Do you know when {} closes?|Can you check the hours of {}?',
       'the office|the library|the post office|the market|the supermarket|the bank|the shopping center|the bakery',
       'I do not have live opening hours. Check the website or call before you go.')
family('Are there any offers on {}?|How much are {} today?|Do you have {} in stock?|Can you check if you have any {} left?',
       'tablets|batteries|books|shoes|notebooks|running shoes|phones|electronics|headphones',
       'I cannot see live prices or stock. Check the product page or ask the seller.')
family('Will you remind me {}?|Set a reminder for {}.|Can you send a reminder {}?',
       'tomorrow|each month|at noon|every Friday|every morning|in ten minutes|this evening',
       'I cannot send reminders. You can set one on your phone.')
save('dialogue-current')

replacements = [('I am ',"I’m "),('I would ',"I'd "),('I have ',"I've "),('I cannot ',"I can't "),
                (' will not '," won't "),(' did not '," didn't "),(' is not '," isn't "),(' does not '," doesn't ")]
for name in ('dialogue-memory','dialogue-social','dialogue-website','dialogue-service','dialogue-writing'):
    for _,split,turns in corpus.load(name):
        if split!='train' or rng.random() > (.38 if name in ('dialogue-memory','dialogue-writing') else .92):
            continue
        out=[]
        for t in turns:
            s=t['text']
            if t['role']=='user':
                s=re.sub('^(Hello[!.] |Hi[!.] |Hi there[!.] |I have a question[.] |Hey, |Can you help[?] )','',s)
                for a,b in replacements:
                    s=s.replace(a,b)
                s=rng.choice(['','Sorry to bother you. ','Okay, so here is the thing. ','Can I ask you something? ',
                              'I hope you can help me with this. ','Quick question. ','Well, ','Actually, ','Thanks. '])+s
                if s.endswith('?'):
                    s+=rng.choice(['','',' I would appreciate your advice.',' Please be brief.',' Thanks in advance!'])
            out.append(s)
        rows.add(tuple(out))
save('dialogue-context')
