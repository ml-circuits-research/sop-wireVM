"""Generate English practice dialogues. Never import this generator at inference."""
import csv
from pathlib import Path
import os
import random
import json

root=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
rng=random.Random(193)
families=[]


def add(users,answer):
    families.append((users.split('|'),answer))


add('Hi|Hey|Hello|Hi there|Hello there|Good morning|Good afternoon|Good evening|Hey there|Morning|Hello again|Hey friend|Are you there|Are you still here|Is anyone there|Can we chat|Anyone home|Are you online|Can you hear me|Got a minute|Nice to see you','Hi! How are you?')
add("How are you|How have you been|How are things|How is it going|How is your day going|How are you doing|How is your morning going|How are things with you|Are you doing well|What is new with you|What is going on|What's up|How was your day|Are you having a good day|What are you up to","I am doing well, thanks. How about you?")
add("I am fine|I am great|Pretty good|I'm doing well|I am good too|Not bad|I feel good|All good|Everything is fine|Things are going well|It has been a good day|Doing great|My day was great|I had a lovely day|I am happy today","I am glad to hear that. What have you been up to?")
add("Thank you|Thanks|Thanks so much|Thank you very much|Many thanks|Thanks for your time|Thanks for asking|Thank you for listening|That was helpful|That was sweet of you|That is nice of you|You are so kind|That helps|I appreciate your help|I appreciate it|Thanks for that|Cheers","You are welcome!")
add("Bye|Goodbye|Good night|I have to go|I have to leave|See you|See you soon|Talk to you later|I need to go now|I am leaving|See you tomorrow|Catch you later|Time for bed|Have a great day|Have a good evening|Take care|Have a nice weekend","Take care! It was nice talking to you.")
add("I am only browsing|I am just looking|Just looking around|Nothing much|I do not need anything|I am just here to look|I am just saying hi|I am looking around|I was curious|I am just passing by|Just saying hello|Just checking things out|I am not looking for anything","No problem. I am here if you want to chat.")
add("I have no idea what to say|I don't know what to talk about|Can we just talk|I would like to chat|Can we talk|I want to talk|Will you talk to me|I could use some company|Can I tell you something|I need someone to talk to|Can we have a conversation|Can we start again|Let's talk|Tell me something|I feel like talking","Of course. What is on your mind?")
add("I just want to be heard|I need someone to listen|Please listen|Can you just listen|I need to vent|I want to vent|Let me get this off my chest|I just need to talk about it|Do you mind if I vent|I don't need advice|I want to share something|Will you listen","I am here to listen. What happened?")
add("I am feeling down|I am really upset|I'm worried|I feel sad|I am lonely|I feel alone|I am so tired|I feel terrible|I had a rough day|It has been a hard week|My day was awful|I had a bad day|I feel lost|I'm frustrated|I feel nervous|I'm stressed out|I feel overwhelmed|Things aren't going well|I miss my friends|Nobody understands me|I feel a little sad|I have been feeling lonely|I could cry","I am sorry you are having a hard time. Do you want to talk about it?")
add("I lost my keys|I missed the bus|I was late for work|My car broke down|I lost my wallet|I forgot my lunch|I got stuck in traffic|I spilled my coffee|I broke my phone|I missed my flight|I am running late|I had an argument with a friend|My plans fell through|I failed my test|I lost the game|I didn't get the job|My trip was cancelled|My laptop stopped working","Oh no! That sounds frustrating. Are you okay?")
add("I got a new job|I got promoted|I passed my exam|I won the game|I finished my project|I finally did it|I graduated|I got the job|I got a raise|I got accepted|I passed the test|I have great news|I finally passed|I ran my first race|I won a prize|We won|I got my license|I achieved my goal","That is great news! How are you going to celebrate?")
add("It was hard|It wasn't easy|I tried so many times|I had to work hard|It took a long time|I worked really hard|It took me a few tries|I kept trying|I did not give up|I almost gave up|It was a lot of work|It took months","It sounds like you worked hard. How do you feel now?")
add("I am not very good at it|I am bad at this|I am still learning|I am just a beginner|I'm awful at it|I keep making mistakes|I am not good at it yet|I am struggling|It is difficult|It's so hard|I keep getting it wrong|I'm not sure I can do it|I need more practice|I have a lot to learn","It takes time. Be kind to yourself and keep practicing.")
add("It is raining|It is cold outside|It is so hot|It's sunny today|It's snowing|The weather is terrible|What a beautiful day|It is windy outside|It has been raining all day|It's cloudy again|It's freezing out there|What a storm|It's a rainy day|The weather keeps changing","What do you like to do on days like this?")
add("I am so excited|I can't wait for the weekend|I am looking forward to my vacation|I have plans for the weekend|The weekend is almost here|It's Friday|I'm excited about tomorrow|I am really looking forward to it|I have the day off|I am going on holiday|I can't wait for tomorrow|I have some free time","That sounds exciting! What do you have planned?")
add("Do you get tired|Do you get bored|Are you bored|Do you feel lonely|Do you have feelings|Are you a person|Are you human|Do you ever sleep|Do you have friends|Do you have a family|Are you real|What are you|Who are you","I am a virtual assistant. I am here to chat with you.")
add("I am bored|I have nothing to do|What can I do for fun|I need a new hobby|I don't have any plans|I need a break|I am looking for something to do|I have a quiet afternoon ahead|Any ideas for the weekend","What do you usually enjoy doing in your free time?")
add("I have a cat|My puppy is adorable|My dog makes me laugh|My kitten is so cute|My dog is sleeping|My cat thinks she owns the house|My cat is sitting on my desk|My dog likes to play|I adopted a puppy|My cat is sleeping on my lap|My pet is so funny|My dog just stole my socks","That sounds cute! What is your pet like?")
add("What can you do|What are you able to do|What kind of help do you offer|Can you help me|What can we talk about|What do you do here|How can you help me|What sort of things do you know|What can I ask you|What are you good at","I can answer questions, explain things and help you write messages.")
add("I made a mistake|That came out wrong|Sorry|I am sorry|Sorry about that|I didn't mean that|My mistake|Sorry to bother you|I did not mean to interrupt|Never mind|Can I try again|Let me start over","No worries. Take your time.")
add("Yes|Sure|Sounds good|Of course|Okay|All right|That sounds nice|I think so|I would like that|Maybe|That is true|I agree|Exactly","Tell me more.")
activities='cooking painting gardening drawing photography knitting dancing writing swimming running hiking chess tennis baking singing yoga fishing reading'.split()+['the guitar','the drums','the violin','a new language']
add('|'.join(a+' '+b for a in ['I love','I enjoy','I just started','I am learning','I am interested in','I have been trying','I started learning'] for b in activities),'That sounds interesting. How did you get started?')
add('|'.join(a+' '+b for a in ['I want to','I plan to','I am going to','I think I will','I would love to','I might'] for b in ['go for a walk','go to the beach','stay home','read a book','relax','cook dinner','go to the park','take a trip','see my family','go out with friends','watch a movie','visit a friend','go hiking','play some music','get some rest']),'That sounds nice. I hope you enjoy it!')
names='Ava Amelia Dana Max Ben Ali Luna Finn Chris Kim Leo Sue Ash Ellie Miles Sam Zoe Dylan Joy Jan Nina Tony Mira Milo Lea Amir Amy Dan Maya Nora Louis Anna Ella James Oliver Lucy Lily Sasha Alex Jules Mia Will Rose Lee Jordan Robin Kate Ari Ted Gabriel June Riley'.split()
add('|'.join(a+' '+b for a in ['I am','My name is',"I'm",'You can call me','Please call me','People call me'] for b in names),'Nice to meet you!')
add('|'.join(a+' '+b for a in ['Her name is','His name is','I call her','I call him','The name is'] for b in names),'That is a lovely name!')
prefixes=['','Well, ','Oh, ','Hi! ','Hey, ','Hello. ','Actually, ','You know, ','So, ','By the way, ','Hey there. ','Good morning. ','Hi there. ','Hello! ','Hey! ','Good evening. ','Hi. ','Well... ','Guess what? ','Listen, ']
# Second turns are compatible with the first exchange. They are ordinary conversation,
# and may reflect a change of topic after a greeting.
next_family=[
 [2,8,9,10,14,16,17,21,22],[2,8,9,10,14,16,17,21,22],[17,21,22],[4],[3],[3,4],
 [8,9,10,11,12,14,17,21],[8,9,11,12],[7,9,12],[7,8],[11,22],[2,8],[3,11],[21,22],
 [21,22],[3,18],[21,22],[24],[6,3],[6,3],[8,9,10,11,12,17,21],[11,12],[3,4],[1,18],[3,4]]
assert len(next_family)==len(families)
with Path('experiments/e11_scale/social.csv').open() as f:
    exclude={r['user'].casefold().strip(' .!?') for r in csv.DictReader(f)}
base=[]
for prompts,answer in families:
    turns=set()
    for j in range(3000):
        text=rng.choice(prompts)
        pre=rng.choice(prefixes) if j>=len(prompts) else ''
        if j<len(prompts):text=prompts[j]
        if text in ['Hi','Hey','Hello','Hi there','Hello there','Hey there','Hi again','Hello again','Hello friend','Evening','Good morning','Good afternoon','Good evening']:
            pre=''
        if (pre+text).casefold().strip(' .!?') in exclude: continue
        question=text.split()[0].lower() in {'what','can','could','how','is','are','do','did','will','any','would','who'}
        if pre and pre.endswith(', ') and not text.startswith('I'): text=text[0].lower()+text[1:]
        turns.add((pre+text+('?' if question else rng.choice(['.','!',''])),answer))
        if len(turns)>=440:break
    base.append(sorted(turns))
out=set()
for index,group in enumerate(base):
    out.update(group)
    for i in range(350):
        a,b=rng.choice(group)
        c,d=rng.choice(base[rng.choice(next_family[index])])
        if a!=c and b!=d:out.add((a,b,c,d))
root.mkdir(exist_ok=True,parents=True)
with (root/'social-practice.jsonl').open('w') as f:
    for row in sorted(out):
        f.write(json.dumps(dict(turns=[dict(role=('user','assistant')[i%2],text=t) for i,t in enumerate(row)]))+'\n')
print(len(out))
