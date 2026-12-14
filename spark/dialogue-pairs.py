"""Write English counterfactual dialogues in adjacent pairs, entirely outside inference."""
from pathlib import Path
import csv
import json
import os
import random
from wirevm.textdata import split_of, sentences

root=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))
rng=random.Random(4211)
choose=rng.choice
def pick(s):return choose(s.split('|'))
def norm(s):return ' '.join(s.casefold().split()).strip(' .?!')

exclude=set()
for name in ['e13_dialogue/cases','e14_pairs/cases','e13_dialogue/contrast']:
    with open('experiments/'+name+'.csv') as f:
        for row in csv.DictReader(f):
            exclude.update(norm(v) for k,v in row.items() if k in ['user','lead','left','right'])

def small():
    return choose([
        (pick('Hi!|Hello there.|Hey there.|Hi there!|Good morning!|Good evening!|Hello!|Howdy!|Hey, are you there?|Hi, is anyone here?|Hi, nice to see you.|Good to see you!'),pick('Hi! How are you?|Hello! How is your day going?|Hi! What is on your mind?')),
        (pick('Could I talk to you?|Can we chat?|Can I tell you something?|I have a question.|I want to share something.|Do you have time for me?|Got time to talk?|Are you busy right now?|Can you hear me?|Can you spare a moment?|I want to talk to someone.'),pick('Of course. What is on your mind?|Sure. I am here to listen.|Of course. Tell me more.')),
        (pick('What sort of bot are you?|Are you a machine?|Who are you really?|What is your name?|Do you have feelings?|Are you a real person?|Are you alive?|Are you an AI?|Are you human or a robot?|Am I talking to a person?|Are you a computer program?|What are you exactly?'),pick('I am a virtual assistant. I am here to chat with you.|I am a virtual assistant.|I am a computer program. I am here to chat.')),
        (pick('How do you feel today?|What have you been up to?|How are you doing today?|How are you today?|Are you doing well?|How was your day?|How is it going?|How are things?|How is your day going?|How about you?|How is life treating you?'),pick('I am doing well, thanks. How about you?|I am here and ready to chat. How are you?')),
        (pick("I am here to look around.|I was just passing by.|I am only browsing.|I'm not looking for help.|Just looking at the site.|I'm only looking.|I just came by to chat.|I'm just having a look around.|I'm just visiting."),pick('Welcome! Take your time.|I am here if you want to chat.|Take your time. I am here if you need me.')),
        (pick("I typed that wrong.|Sorry about the spelling.|I made a mistake.|Sorry, wrong chat.|That was a typo.|Sorry about that!|Sorry to bother you.|Oops, wrong person.|I did not mean to send that.|I'm not sure what to say.|I need a second."),pick('No worries. Take your time.|That is okay. Take your time.|No worries!'))])

def medium():
    return choose([small(),
        (pick('What exactly can you do?|How can you help me?|What can we talk about?|What do you know?|What are you good at?|What sort of things can you help with?|What could we discuss?|Can you tell me what you do?'),pick('We can talk about your day, your plans or your interests.|I can listen and talk with you about your day.')),
        (pick('Thanks a lot.|Thank you!|Much appreciated.|Thanks for that.|Thank you very much!|Thanks for your time.|I appreciate that.|Thanks for being so nice.|Thanks for listening to me.'),pick('You are welcome!|Of course. I am glad to help.|You are very welcome.')),
        (pick("Can we switch subjects?|New topic.|Can I change the subject?|Let's start again.|I want to ask something else.|I have another question.|Let's try another topic.|Let's change the subject.|I would like to start over.|Let's move on."), pick('Sure. What would you like to talk about?|Of course. What is on your mind?')),
        (pick("I had a busy day.|I have news.|I want to tell you about my day.|You won't believe what happened.|I have something to tell you.|It's been a long day.|A lot has happened lately.|Something happened today.|Guess what happened today!|What a day!"), pick('What happened?|Tell me about it.|How did it go?'))])

def prefix():
    rows=[]
    if rng.random()<.82: rows+=list(small())
    for _ in range(choose([0,0,1,1,2])):
        q,a=medium()
        if q not in rows and a not in rows:rows.extend([q,a])
    return rows


def decorate(s):
    pre=pick('||||||Well, |Honestly, |Actually, |Oh, |So, |By the way, |You know, |Anyway, |Hey, ')
    return pre+(s if not pre or s.startswith('I') else s[:1].lower()+s[1:])

def positive():
    return pick('That is wonderful!|That is good to hear. What made your day?|I am glad to hear that!|That sounds great! Tell me more.|That is great news!|I am happy for you.|That sounds wonderful. What was the best part?')

def negative():
    return pick('I am sorry to hear that. What happened?|That sounds hard. Do you want to talk about it?|I am sorry you are having a hard time. Do you want to talk about it?|I am sorry to hear that.|That sounds difficult. I am here to listen.|Oh no! What happened?|That sounds frustrating. Are you okay?')

def win():
    return pick('Congratulations! How are you going to celebrate?|That is great news! How are you going to celebrate?|You did it! How do you feel now?|Congratulations! You must be proud.|I am happy for you. How did you do it?')

def loss():
    return pick('I am sorry. That sounds disappointing.|That must be frustrating. Do you want to talk about it?|That is disappointing. What happened?|I am sorry to hear that. Do you want to try again?')

def social():
    history=prefix()
    kind=rng.randrange(16)
    if kind<3:
        p=pick("I feel |I'm feeling |I am feeling |Today I feel |I am |I'm |I have been feeling |I was feeling |Lately I have been feeling |I feel so |I am very |I'm really |Today I'm ")
        end=pick('.|!| today.| right now.| this morning.| these days.| tonight.| this week.| this evening.| at the moment.')
        a=p+pick('happy|excited|wonderful|good|fantastic|great|calm|cheerful|proud|relaxed|amazing|fine|positive|hopeful|better|terrific|glad|delighted')+end
        b=p+pick('sad|terrible|scared|worried|nervous|lonely|upset|angry|anxious|disappointed|afraid|frustrated|unhappy|miserable|awful|down|stressed|bad|tired|hopeless|alone|lost|uncomfortable|sick|depressed|exhausted')+end
        x,y=positive(),negative()
    elif kind==3:
        p,q=choose([('I feel ','I do not feel '),('I feel ',"I don't feel "),('I am ','I am not '),("I'm ","I'm not "),('I was ',"I wasn't "),('I am feeling ','I am not feeling '),('I felt ',"I didn't feel ")])
        end=pick('happy|good|great|well|okay|fine|comfortable|safe|better|relaxed|calm|confident|ready|very good|very happy|all right')+pick('.| today.| now.| about it.| at all.| tonight.| this morning.')
        a,b=p+end,q+end.replace(' at all.','.')
        a=a.replace(' at all.','.')
        x,y=positive(),negative()
    elif kind in (4,5):
        obj=pick('My day|My holiday|My vacation|The weekend|The trip|The party|The meeting|The event|The lesson|My morning|My afternoon|My evening|Our dinner|My date|My birthday|The game|The show|My visit|My interview|The journey|My flight|The wedding|The movie|My first day|My week|The picnic|The class|The test|The experience|The performance|The festival|My weekend|The walk|My presentation|The food|It')
        p=obj+pick(' was | was really | was so | was pretty | turned out to be | was absolutely | was just ')
        a,b=p+pick('great|amazing|fantastic|incredible|lovely|perfect|a success|wonderful|a lot of fun|awesome|beautiful|excellent|fun|brilliant|so good|the best|really nice|exciting|pleasant|enjoyable')+'!',p+pick('terrible|a disaster|bad|the worst|awful|a mess|horrible|disappointing|dreadful|a nightmare|boring|a failure|stressful|a waste of time|exhausting|a complete mess|unpleasant')+'.'
        x,y=positive(),negative()
    elif kind in (6,7):
        actor=pick('I|I|I|I|We|My friend|My son|My sister|My daughter|My brother|My partner|My best friend|My wife|My husband|My team|Our team')
        p=actor+pick(' | just | finally | actually | ')
        g,h=choose([('won','lost'),('passed','failed'),('got',"didn't get"),('made',"didn't make"),('finished',"couldn't finish"),('won','did not win'),('passed',"didn't pass")])
        obj=pick({'won':'the match|the competition|the game|the race|the tournament|the contest|the final|the championship|the challenge','passed':'the test|the exam|the interview|the course|the entrance exam|the driving test|the final exam|the audition|the math test','got':'the job|the offer|a promotion|the position|the part|a place|the scholarship|the role|a raise|accepted|into college|the award','made':'the team|the final|it|the list|it through|the cut','finished':'the project|the course|the race|the task|the book|the work|the program|the marathon'}[g])
        a,b=p+g+' '+obj+'!',p+h+' '+obj+'.'
        x,y=win(),loss()
    elif kind==8:
        item=pick('my keys|my bag|my wallet|my glasses|my phone|my dog|my cat|my ring|my passport|my ticket|my watch|my camera|my laptop|my suitcase|my puppy|my kitten|my coat|my purse|my notebook|my headphones|my hat|my book')
        history.extend([decorate(pick('I lost |I cannot find |I seem to have lost |I have lost ')+item+'.'),pick('Oh no! Where did you last see it?|I am sorry to hear that. What happened?')])
        a=pick('I found it!|It turned up!|I have it back now.|Good news, I found it.|It was at home!|Everything is fine now.|Found it!|I got it back!|We found it in the end.|It was right here all along!|I finally found ' + item + '!')
        b=pick("Still no luck.|It's still gone.|I still can't find it.|It is still missing.|No luck so far.|I looked everywhere but nothing.|I am really upset about it.|I have not found it.|I am still looking for "+item+'.')
        x,y=pick('What a relief!|I am glad you found it!|That is good news!|I am glad to hear that!'),negative()
    elif kind==9:
        p=pick('That |It |Your answer |Your reply |Your last message |The explanation |Your response |What you said |That advice |Your suggestion |Your idea |That last answer |Your comment ')
        g,h=choose([('helped','did not help'),('was helpful',"wasn't helpful"),('was great','was terrible'),('made sense','made no sense'),('was useful','was useless'),('was right','was wrong'),('made me feel better','made me feel worse'),('answered my question',"didn't answer my question"),('was correct','was incorrect'),('was clear','was confusing'),('worked',"didn't work")])
        a,b=p+g+'.',p+h+'.'
        x,y=pick('I am glad that helped.|I am glad to hear that!|I am happy to help.'),pick('Sorry, I misunderstood. Could you say it another way?|I am sorry. What did I miss?|Sorry about that. Can we try again?')
    elif kind==10:
        a=pick('I have to go.|I need to leave.|Bye!|I have to run.|I should get going.|I want to end the chat.|I am done for today.|I need to go now.|See you later!|Goodnight!|I will talk to you later.|Time to go.|Got to go.|I am heading out.|I should go now.|Goodbye for now.|See you soon.')
        b=pick('I want to keep talking.|Can we talk some more?|Please stay.|I would like to continue.|Can we keep going?|I have more to say.|I am not done yet.|I want to stay a little longer.|I am not ready to go.|Do you have more time?|Can we chat a little longer?')
        x,y=pick('Take care! It was nice talking to you.|Goodbye! Take care.|See you later!|Have a good day!'),pick('Of course. I am here to listen.|Sure. What would you like to talk about?|Of course. Tell me more.')
    elif kind==11:
        a=pick("Please listen.|I only need you to listen.|No advice, please.|I just want to talk.|Don't give me advice.|Can I just vent?|Could you hear me out?|I could use someone to talk to.|I need somebody to listen.|Please don't try to fix it.|Let me tell you about it.|I want to talk about it.")
        b=pick("I don't want to talk about it.|Can we drop it?|Let's leave it there.|I would rather not talk about it.|I am not ready to talk.|Can we discuss something else?|Please change the subject.|I would prefer to move on.|Forget I said anything.|I want to change the topic.|Enough of that subject.")
        x,y=pick('Of course. I am here to listen.|I am listening. Take your time.|Go ahead. I am listening.'),pick('Of course. We can talk about something else.|That is okay. We can change the subject.|Sure. What would you like to talk about?')
    elif kind==12:
        pet=pick('dog|cat|kitten|puppy|bird|rabbit|parrot|horse|hamster|pet')
        p=pick('My |Our |My little |Our new |My favorite ')+pet
        a,b=p+pick(' is so cute!| makes me laugh.| is sleeping next to me.| is playing outside.| looks adorable.| is sitting on my lap.| did something funny.| is chasing a ball.| loves to play.'),p+pick(' is missing.| got lost.| is sick.| got hurt.| ran away.| is at the vet.| is not feeling well.| disappeared.| is badly hurt.| is gone.')
        x,y=pick('That sounds cute! What is your pet like?|That sounds adorable!|That is so sweet! Tell me more.'),pick('I am sorry to hear that. What happened?|Oh no! I hope everything is okay.|I am sorry. That must be hard.')
    elif kind==13:
        a=pick('I like |I am interested in |My hobby is |I have been learning |I love |I recently started |I enjoy |My favorite thing is |I am trying |I want to learn more about ')+pick('music|painting|photography|tennis|running|drawing|swimming|writing|reading|hiking|playing guitar|playing piano|learning French|chess|dancing|yoga|cooking|gardening|football|fishing|traveling|knitting|playing games|programming|making music|making pottery|singing|woodworking|playing the violin')+'.'
        b=pick("I can't do it.|I am terrible at it.|I'm so bad at this.|I don't think I can do it.|I keep making mistakes.|This is harder than I expected.|I'm still not good at it.|I messed it up again.|I'm struggling to learn.|It is really difficult for me.")
        x,y=pick('That sounds interesting. How did you get started?|What do you enjoy most about it?|That sounds fun! How long have you been doing that?'),pick('It takes time. Be kind to yourself and keep practicing.|It is okay to make mistakes. Keep practicing.|Do not give up. It takes practice.')
    elif kind==14:
        a='I missed '+pick('my appointment|my train|my flight|my chance|my meeting|my bus|my connection|my ride|my interview|the game|my exam|my class')+'.'
        b=pick('I am planning |I am looking forward to |I cannot wait for |We are going to have |We are planning |I am excited about |I have plans for ')+pick('a picnic|a holiday|a trip|a walk|a party|dinner with friends|a movie|a family dinner|a day at the beach|a date|a short break|a visit to the park|a quiet evening|a concert|a nice weekend|lunch together|a celebration|a night out|a weekend away')+'.'
        x,y=negative(),pick('That sounds nice. I hope you enjoy it!|That sounds like fun!|I hope you have a great time.')
    else:
        a=pick("I don't get it.|Why do you keep saying that?|What does that mean?|Are you sure about that?|You are repeating yourself.|You missed my point.|That's nonsense.|That is not what I said.|You are not making sense.|This is getting repetitive.|You have already told me that.|You're not listening.|You misunderstood me.|That is not what I asked.|I am confused by your answer.|You said that already.|Please stop repeating that.|That is completely unrelated.")
        b=pick('I understand now.|I see what you mean.|I got it now.|I get it.|I see now.|I agree with you.|That makes sense now.|That is just what I meant.|Now I understand.|That answers my question.|That is exactly right.|Thanks for explaining.')
        x,y=pick('Sorry, I misunderstood. Could you say it another way?|I am sorry. What did I miss?|Sorry about that. Can we try again?'),pick('I am glad that helped.|I am glad to hear that!|You are welcome!')
    # Use the same discourse prefix on either branch.
    state=rng.getstate()
    left=decorate(a)
    rng.setstate(state)
    right=decorate(b)
    return history+[left,x],history+[right,y]


def make_pair(domain,fn,count):
    seen=set()
    with (root/(domain+'.jsonl')).open('w') as f:
        while len(seen)<count*2:
            arms=fn()
            if any(norm(u) in exclude for arm in arms for u in arm[::2]):continue
            if any(len(set(map(norm,arm[1::2])))!=len(arm)//2 for arm in arms):continue
            if any(tuple(arm) in seen for arm in arms):continue
            cuts=[[(('user','assistant')[i%2],sentences(s)) for i,s in enumerate(arm)] for arm in arms]
            if len({split_of(json.dumps(c)) for c in cuts})!=1:continue
            for arm in arms:
                seen.add(tuple(arm))
                f.write(json.dumps(dict(turns=[dict(role=('user','assistant')[i%2],text=s) for i,s in enumerate(arm)]))+'\n')
    print(domain,len(seen))

if __name__=='__main__':
    make_pair('paired-social',social,9000)
