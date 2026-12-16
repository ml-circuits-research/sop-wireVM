"""Authored training text only. No model or runtime imports this module."""
from pathlib import Path
import os,random
root=Path(__file__).resolve().parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
work=base/'e27'
work.mkdir(exist_ok=True)
# A topic in a user message can occur in several different situations.
data={
'activity':(
'cycling fishing skiing running drawing swimming reading cooking painting gardening bowling climbing sailing surfing baking knitting sewing skating chess football tennis boxing basketball photography writing yoga dancing singing acting programming camping diving archery pottery woodworking hiking golf baseball embroidery weaving',
[
('I started learning #.|I am getting into #.|I recently took up #.|I have been trying #.|I started # last week.|I am new to #.|I just tried # for the first time.|I think I want to try #.|I am taking lessons in #.|My friend got me into #.', 'I hope you enjoy #.|What got you interested in #?|How do you like # so far?'),
('I really love #.|I am quite good at # now.|I had so much fun with # today.|I finally got better at #!|I made some progress with #.|I am proud of my progress in #.|I am really enjoying #.|I had a great time with #.|I did well at # today.|I have fallen in love with #.', 'I am glad you enjoy #.|It sounds like # is going well.'),
('I am having trouble with #.|I feel terrible about my progress in #.|I keep making mistakes in #.|I am struggling with #.|I feel like giving up on #.|I find # so frustrating.|I am no good at #.|I am disappointed with my progress in #.|I had a rough time with #.|I am getting nowhere with #.', 'Learning takes time. I hope # gets easier.|What part of # is difficult for you?|I am sorry # has been so frustrating.'),
]),
'travel':(
'Rome Lisbon Cairo Seattle Madrid London Prague Toronto Athens Paris Boston Berlin Moscow Sydney Vienna Tokyo Lima Milan Dublin Venice Austin Portland Cambridge Oxford Dallas Seoul Istanbul Chicago Osaka Barcelona Helsinki Oslo Florence Houston Brussels Warsaw Miami Denver Vancouver Glasgow Budapest Zurich Stockholm Montreal Amsterdam',
[
('I am going to # next month.|I am planning a trip to #.|I have a ticket to #.|I want to travel to #.|I am leaving for # tomorrow.|I will be in # soon.|I booked a flight to #.|I am on my way to #.|We are heading to #.|I am visiting # this weekend.', 'I hope you have a great time in #.|What are you planning to do in #?|Have you been to # before?'),
('I just got back from #.|We loved our trip to #.|I had an amazing time in #.|We spent a week in #.|I went to # last month.|I had a lovely holiday in #.|I had so much fun in #.|I fell in love with #.|My visit to # was wonderful.|I had a wonderful time in #.', 'What did you like most about #?|It sounds like you enjoyed #.'),
('I had to cancel my trip to #.|My flight to # got cancelled.|We cannot go to # after all.|My trip to # fell through.|I missed my flight to #.|I cannot make it to # now.|I never made it to #.|We had to give up our plans to visit #.|I had to postpone my visit to #.|I am disappointed about missing my trip to #.', 'I am sorry you missed your trip to #.|I hope you get another chance to visit #.'),
]),
'animals':(
'dog cat kitten puppy hamster mouse horse parrot turtle snake lizard rabbit bunny bird duck chicken goat pony fish ferret hen sheep pig monkey donkey calf hedgehog canary gerbil rat gecko tortoise cockatiel chinchilla goldfish budgie pigeon',
[
('I have a new #.|I just got a #.|I adopted a # yesterday.|My family has a new #.|I brought my new # home.|I have a pet #.|I finally got a #!|My new # is adorable.|My sister gave me a #.|I am looking after a #.', 'What is your # like?|Does your # have a name?|I hope you enjoy spending time with your #.'),
('I cannot find my #.|My # went missing.|I lost my #.|My # has disappeared.|My # got out this morning.|I am still looking for my #.|I am worried about my missing #.|My # has been gone all day.|My # is nowhere to be found.|I have been looking everywhere for my #.', 'I hope you find your # soon.|That sounds worrying. I hope your # is safe.'),
('My # came back!|I found my #!|My # is safe now.|My # is home again.|We finally found our #.|Good news! My # is back.|My neighbor found my #.|Someone brought my # home.|My # is back with me.|I got my # back!', 'I am glad your # is safe.|What a relief! I am glad your # is back.'),
]),
'belongings':(
'wallet watch coat phone camera bag key ring hat scarf jacket suitcase backpack bicycle laptop tablet notebook umbrella necklace passport ticket badge book purse bracelet guitar bike computer charger pen helmet uniform photo document card letter radio violin',
[
('I lost my #.|I cannot find my #.|I misplaced my #.|I think I left my # on the train.|My # is missing.|I have no idea where my # is.|I spent all day looking for my #.|I forgot where I put my #.|I am trying to find my #.|I think someone took my #.', 'Where did you last see your #?|I hope you find your # soon.'),
('I found my #!|I finally got my # back.|Someone returned my #.|My # turned up.|My # was in the car.|I have my # back.|I just found my #.|My friend found my #.|My # was at home the whole time.|I found my # under the bed.', 'I am glad you found your #.|What a relief! You got your # back.'),
('I have a new #.|I just bought a #.|Someone gave me a new #.|I am excited about my new #.|My parents got me a #.|I finally got a new #.|I got a # for my birthday.|I love my new #.|I bought myself a new #.|I got a new # today.', 'I hope you enjoy your new #.|What do you like about your new #?'),
]),
'events':(
'interview presentation exam meeting competition concert lesson race audition performance game class appointment test match show speech review rehearsal workshop ceremony conference exhibition project lecture tournament debate assessment demonstration talk wedding party festival trip',
[
('I have a big # tomorrow.|My # is next week.|My # is coming up.|Tomorrow is my #.|I am getting ready for my #.|I am looking forward to my #.|I am excited about my #.|I have my # this afternoon.|My # is in a few days.|I am preparing for my #.', 'Good luck with your #!|I hope your # goes well.|How are you feeling about your #?'),
('My # went really well!|I did well at my #.|My # was a success!|I am delighted with how my # went.|My # went better than I expected.|I had a great # today.|I am happy about my #.|The # went perfectly.|My # was a big success.|My # worked out in the end.', 'I am glad your # went well.|That is great news about your #!'),
('My # went badly.|I am upset about my #.|My # was a disaster.|I messed up my #.|I am disappointed with how the # went.|My # did not go as planned.|I had an awful # today.|I feel terrible about the #.|My # was a complete mess.|The # went horribly wrong.', 'I am sorry your # went badly.|What went wrong with the #?'),
])}

# Each earlier topic is crossed with different subsequent events.
follow={
'activity':[(2,'It is much harder than I thought.|I am still making mistakes.|I almost gave up.|Today it went badly.|It has been a struggle.'),(1,'I finally got the hang of it!|It is going really well.|I am having so much fun now.|It went better today.|I am getting better every day.')],
'travel':[(2,'The flight was cancelled.|We had to cancel it.|I could not go in the end.|We missed the flight.|I had to stay home instead.'),(1,'I had a wonderful time there.|It was a beautiful city.|I loved every minute of the trip.|I really enjoyed my time there.|I never wanted to leave!')],
'animals':[(1,'But I cannot find it now.|It went missing this morning.|It has disappeared.|I am still looking for it.|It got out last night.'),(2,'We finally found it!|It came back this morning.|It is safe now.|It is home again.|It came home last night.')],
'belongings':[(1,'I just found it!|My sister brought it back.|It turned up at home.|Someone returned it.|I got it back today.'),(0,'Now I cannot find it.|I left it somewhere.|It is gone now.|Unfortunately I lost it.|I have been searching all day for it.')],
'events':[(2,'It went terribly.|I made a mess of it.|It was a disaster.|It did not work out.|I am disappointed with how it went.'),(1,'It went so well!|It was a success!|I did better than I expected.|I could not be happier with the result.|It went perfectly!')]}

def domains():return ['scene-'+d+'-v1' for d in data]

def dialogues(name):
    import re
    rng=random.Random(612+list(data).index(name))
    words,patterns=data[name]
    for number,subject in enumerate(dict.fromkeys(words.split())):
        def render(s,word=subject):
            return re.sub(r'\ba ([aeiou])',r'an \1',s.replace('#',word))
        def reply(intent):
            return render(rng.choice(patterns[intent][1].split('|')))
        def ask(intent):
            return render(rng.choice(patterns[intent][0].split('|')))
        for intent,(questions,_) in enumerate(patterns):
            for i,q in enumerate(questions.split('|')):
                yield subject,f'{number}-solo-{intent}-{i}',[render(q),reply(intent)]
        for order,(intent,updates) in enumerate(follow[name]):
            initial={'animals':(0,1),'belongings':(0,2)}.get(name,(0,0))[order]
            for j,msg in enumerate(updates.split('|')):
                for i,first in enumerate(rng.sample(patterns[initial][0].split('|'),3)):
                    yield subject,f'{number}-follow-{intent}-{j}-{i}',[render(first),reply(initial),msg,reply(intent)]
        # Last explicitly introduced topic takes precedence, independent of the first one.
        for i in range(12):
            other=rng.choice([s for s in words.split() if s!=subject])
            a,b=rng.sample(range(3),2)
            request,answer=[render(rng.choice(group.split('|')),other) for group in patterns[a]]
            yield subject,f'{number}-switch-{b}-{i}',[request,answer,ask(b),reply(b)]
