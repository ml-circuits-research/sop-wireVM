"""English practice scenes with topic changes and longer context. Training data only."""
from pathlib import Path
import os
import random
import json

root=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
rng=random.Random(391)
pick=rng.choice


def choose(s):
    return pick(s.split('|'))


def line(groups,response):
    return [choose(groups),choose(response)]


def intro():
    return pick([
        line('Hi there!|Hello!|Hey.|Hello again.|Hi there, are you free?|Anybody here?|Hi, are you around?|Good morning to you.|Evening!|Hello there.|Hey, nice to see you.|Hi, I am back.|Hi! Are you there?|How is it going today?|Hey how are you doing?|How are things going today?', 'Hi! How are you?'),
        line('I am only having a look.|I just came to look around.|Nothing special, just visiting.|Just wanted to say hello.|I am just checking out the site.|I am only here to browse.|I have a minute to spare.|Just browsing.|No questions yet.|I am not looking for anything today.', 'Welcome! I am here if you want to chat.'),
        line('Are you real or a computer?|Who are you exactly?|Am I chatting with a person?|What is your name?|Who am I speaking to?|Is this a bot?|Do you ever get hungry?|Do you have a real life?|Are you alive?|Do you have emotions?|Do you get bored with this?|Can you feel things?|Are you an actual human?', 'I am a virtual assistant. I am here to chat with you.'),
        line('Can I ask you something?|Could we have a chat?|I have something on my mind.|Got a second?|Can we speak for a bit?|Are you free for a chat?|I have a story to tell.|Do you mind if we talk?|I want to chat for a bit.|May I tell you something?', 'Of course. What is on your mind?'),
        line('I am not sure where to start.|I have no idea how to begin.|I forgot what I was going to say.|Sorry I typed that wrong.|I made a typo.|I sent that too early.|I hit the wrong key.|Let me try that again.|I need a moment.|Can we start from the beginning?', 'No worries. Take your time.')])

def topic():
    return line("What can you do here?|What can you help me with today?|What do you know about?|Can you tell me what you can do?|What sort of questions can I ask?|What topics do you like?|What kinds of conversations can you have?|How much do you know?|Are you good at conversation?|What are we going to talk about?", "We can talk about your day, your plans or your interests.")


def end():
    return line("I need to get going.|Well I have to run.|Have to go now.|It is time for me to go.|I should leave.|It is time for bed.|I have to get back to work.|Talk later!|See you next time.|Catch you soon.|Bye bye.|I have to get going now.|I should head out.|Good night for now.|All right, see you.|Have a good one.|I'll talk to you tomorrow.|Time to say goodbye.|I am off now.|Gotta go.|Time for me to leave.", "Take care! It was nice talking to you.")


def thanks():
    return line("Thank you for that.|I really appreciate you listening.|Thanks for talking with me.|That helps a lot.|It was nice to chat.|You are very sweet.|Many thanks for listening.|You have been kind.|That made me feel better.|Thanks for being here.|I enjoyed that.|Thanks for your help today.|I appreciate your time.|It was great to talk to you.|Glad I had this chat.|Thanks for the encouragement.", "You are welcome!")


def repair():
    return line("You are repeating the same thing.|Why did you repeat that?|Stop repeating yourself.|You already said that.|You are going in circles.|You keep saying the same words.|Why are you going in circles?|That is not what I meant.|That was a strange answer.|You misunderstood my question.|That has nothing to do with it.|What are you talking about?|You did not get it.|That made no sense.|You are saying random things.|You got it all wrong.|That is not related.|You completely missed the point.|Stop saying that.|You make no sense.|That is nonsense.|You are not listening to me.|That is a weird reply.|You are confused.|What a ridiculous answer.|You missed my point.|You sound like a broken record.","Sorry, I misunderstood. Could you say it another way?")


def shift():
    return line("Can we change the subject?|Let's talk about something else.|Forget about it.|Can we move on?|Enough of that.|I have a different question.|Can we start fresh?|I want to discuss something different.|Let's change the topic.|Can we try something else?|A different topic please.", "Sure. What would you like to talk about?")


def pause():
    return line("Really now?|Seriously?|Huh?|What do you mean by that?|Is that right?|Are you sure about that?|You think so?|Is that so?|Why is that?|Hmm.|What makes you think that?|I am not following.|I'm confused.|What do you mean exactly?|I don't get it.|I don't understand you.|How come?", "I may have misunderstood. What did you mean?")


def unknown():
    a,b=pick('one two three four five six seven eight nine ten 5 6 7 8 9 11 12 54 35 31'.split()),pick('13 14 15 22 27 32 ten nine eight six'.split())
    op=pick(['plus','minus','times','divided by','+','-','*'])
    expr=f'{a} {op} {b}'
    return [choose('Can you calculate |How much is |What is |Do you know what is |Please calculate |How much would it be, |Tell me the answer to ')+expr+'?', 'I cannot do that calculation here.']


def facts():
    item=choose('computers|history|the universe|people|life|the moon|nature|travel|language|science|the ocean|art|music|technology|the future|our planet|space|the internet|society|humanity|the stars|animals|the earth|the world|the sky|robots|dreams')
    return [choose("Tell me about |What do you think about |What can you tell me about |Do you know anything about |Can we talk about |How much do you know about |Have you ever thought about |What do you make of |I want to talk about |Do you understand ")+item+'?', 'What interests you most about it?']


def idea():
    return line("Is everyone good or bad?|Do you believe in love?|Why are people so different?|What is the meaning of life?|Is the world a good place?|What makes a person happy?|Do we have free will?|Are we alone in the universe?|Is life fair?|Why do we dream?|Do you think people can change?|Are humans kind or cruel?|Is there life on other planets?|Can machines think?|Do you think dreams come true?|Do you think life has a purpose?|Is money good or bad?|What do you believe in?|What is real happiness?|Is the future bright or dark?|What do you think about life?|What is your opinion of people?", "That is an interesting question. What do you think?")


def job():
    role=choose('a scientist|a student|a teacher|an engineer|a programmer|a software developer|a designer|a nurse|a computer scientist|a writer|a manager|a researcher|a chef|a doctor|a musician|a photographer|an artist|a lawyer|a pilot|a carpenter|a driver|an architect|an accountant|a professional cook|a librarian|a data scientist|a web developer|a university student|a mathematician|a mechanic')
    return [choose("I'm |I am |I work as |I make my living as |I've been working as |By the way, I am |I just started working as |My job is being ")+role+'.','That sounds interesting. What do you like about it?']


def names():
    who=choose('Marco|Alina|Luca|Tara|Nora|Jonathan|Matt|Andre|Elena|Julie|Anna|Theo|Rosa|Jim|Taylor|Chris|Tom|Zara|Luna|Grace|Art|William|Victoria|Bella|Luis|Sarah|Hans|Sam|Dario|Will|Dina|Adam|Fiona|Sophie|Harry')
    prefix=choose("Hey, I'm |Hello, my name is |My friends call me |I go by |By the way, I am |My name is |Everyone calls me |Hi there, you can call me ")+who
    if rng.random()<.38:
        return [prefix+choose('. Who are you?|! What about you?|, and you?|. Are you a real person?|. Who am I speaking to?'), 'I am a virtual assistant. I am here to chat with you.']
    return [prefix+choose('. Nice to meet you.|!|.|. Happy to meet you.|. Good to meet you.'),'Nice to meet you!']


def negative():
    mood=choose('sad|tired|alone|lonely|miserable|frustrated|upset|exhausted|lost|angry|worried|unhappy|stressed|overwhelmed|nervous|disappointed|anxious|scared|down|terrible|awful|empty|left out|helpless|homesick|uncomfortable')
    s=choose("I'm feeling |I have been feeling |Lately I feel |I am |I feel |Today I feel |I've been feeling |I am feeling |I was feeling |I'm ")+choose("a little |really |quite |so |pretty |very |")+mood+choose(".| today.| at the moment.| tonight.| right now.| again.")
    return [s,'I am sorry you are having a hard time. Do you want to talk about it?']


def support():
    return line("I need a friend.|Nobody called today.|I miss having someone to talk to.|I haven't been out for days.|No one seems to care.|Nobody talks to me anymore.|My friends are far away.|I miss my family.|I don't feel like I belong.|Everyone is busy except me.|I wish I had some company.|I wish I had a friend.|I feel like nobody wants me around.|It's quiet here without my family.|I don't know anyone here.|I feel so alone sometimes.|I'm all by myself again.|I need some company tonight.|No one understands me.|I wish someone would listen.|I am on my own tonight.|I feel like an outsider.|I don't fit in here.|I miss talking to people.","I am here with you. Would you like to talk?")


def listen():
    return line("Please just hear me out.|I do not want any advice.|Can you listen to me?|All I want is someone to listen.|I could use a listener.|I want to get it off my chest.|Let me vent for a minute.|I just need to complain for a bit.|No advice please.|Will you just hear me out?|I would like you to listen.|I just wanted to vent.|Can I talk to you for a minute?|Please stay and talk to me.|Can you keep me company for a bit?|Do you have time to talk?|Will you stay with me for a while?|Can we just sit and talk?|Please talk to me.|I need to talk to somebody.","Of course. I am here to listen.")


def setback():
    event=choose("my trip was cancelled|my computer crashed|my bus never came|my car wouldn't start|my train was cancelled|my train left without me|I missed my flight|I fell over|I lost my phone|I broke my glasses|I had a fight with a friend|I missed the train|I lost the game|I failed an exam|I forgot my keys|my friend let me down|my flight was delayed|my friend cancelled our plans|I lost my job|my plans fell apart|I got bad news|my attempt failed|everything went wrong|I made a mess of it|the results were awful|it was a complete disaster|I had a terrible day|it all went wrong|my bike was stolen|I was stuck in traffic|I got rejected")
    return [choose("Unfortunately |I can't believe |Today |Well, |I'm upset because |It turns out |I had a bad day because |Just my luck. |Guess what, |Yesterday |")+event+choose(".|!| again."),'Oh no! That sounds frustrating. Are you okay?']


def success():
    event=choose("I got the job|I passed my exams|I graduated|I got accepted|I won the race|I got into college|I passed the interview|my team won|I got a promotion|I finished my degree|I won a prize|I did it|I got my first paycheck|I got the results I wanted|I finally made it|I passed my driving exam|I got into my dream school|I got a new job|my hard work paid off|we won the competition|we are getting married|we just got engaged|I passed my final exam|I got my first customer|I sold my first painting|I got a raise")
    return [choose('Good news! |Guess what, |I am so excited because |You know what? |I can hardly believe |Great news, |Can you believe |Today |Finally |')+event+choose('!|.| today!'),'Congratulations! How are you going to celebrate?']


def relief():
    return line("It all worked out in the end.|It went really well after all.|I feel so much better now.|It's all fine now.|I found it!|It was a success in the end.|The next try was amazing.|I finally got it right.|I was worried for nothing.|It turned out great.|It turned out better than I thought.|I'm relieved now.|I can finally relax.|I'm glad that's over.|What a relief!|That is a weight off my shoulders.|I can't believe how well it went.|Everything is okay now.|We found him!|We found her!|It worked this time.|I am so relieved.|I feel better already.","I am glad to hear that!")


def mood():
    return line("I feel fantastic.|I am in such a great mood!|I had a wonderful morning.|It's been an amazing day.|Everything is going great.|I am so excited today.|I feel amazing right now.|I am so happy right now.|I feel great today.|I had a really nice afternoon.|I'm in a good mood.|I'm having a lovely evening.|I am feeling cheerful.|I'm feeling good today.|I am having a nice day.|I feel happy for once.|My day is going really well.|I am thrilled!","That is good to hear. What made your day?")


def plans():
    plan=choose('a quiet night at home|dinner with some friends|a trip to the beach|a picnic|a walk in the park|a new movie|a concert|a party|a visit to my family|lunch with my parents|a nice meal|a hike|a weekend away|a game of cards|a little reading|a short trip|a night out|a day in the mountains|a long walk|a holiday|a family dinner|a celebration|a day off|a meal together|a weekend at home|some time with friends')
    return [choose("How about |I'm thinking about |We have plans for |We're going for |I was thinking of |I have time for |We're planning |I am looking forward to |Maybe |I could use |I would like |We decided on ")+plan+choose('.|!| tonight.| this weekend.'),'That sounds nice. I hope you enjoy it!']


def activity():
    a=choose('chess|writing|painting|soccer|baking|sports|dancing|singing|music|reading|growing flowers|travel|photography|drawing|playing the guitar|playing the piano|making pottery|learning Spanish|gardening|playing tennis|cooking|knitting|hiking|swimming|fishing|programming|learning a language|watching movies|building things|making music|running|playing games')
    return [choose("I'm learning about |I have been trying |I love |I'm trying |My hobby is |I just took up |I like |I have been learning about |My favorite thing is |I am interested in |I spend my free time |I've been getting into |I started |I have been doing a lot of ")+a+choose(".| lately.| these days.| in my spare time.|!"),"That sounds interesting. How did you get started?"]


def learning():
    return line("I don't have much experience.|I still make so many mistakes.|It's not going very well.|I'm not any good yet.|I'm just starting out.|I'm hopeless at it.|I am finding it hard.|I don't think I have any talent.|I need a lot more practice.|I sound terrible.|The results are terrible.|I still have a lot to learn.|I've only been doing it for a week.|I can't seem to get it right.|It's harder than I thought.|It is difficult for me.|I am struggling with it.","It takes time. Be kind to yourself and keep practicing.")


def weather():
    return line("What a cold day.|It has been pouring all afternoon.|It looks like snow.|It's really windy today.|It's raining again here.|What a sunny morning.|It's too hot to go out.|The sun is out.|The weather isn't great.|It might snow later.|I think a storm is coming.|It is starting to rain.|Looks like rain today.|The weather is getting worse.|It's a beautiful day outside.|We got some rain today.|The sky is grey again.","What do you like to do on days like this?")


def pet():
    animal=choose('dog|puppy|kitten|cat|rabbit|parrot|hamster')
    if rng.random()<.35:
        return ['My '+animal+choose(' got lost.| is missing.| ran away today.| has disappeared.| is not feeling well.| is sick.| is hurt.| is at the vet.'),'I am sorry to hear that. What happened?']
    return [choose('Our |My |My new |Our little ')+animal+choose(' is sleeping.| likes to play.| did something funny.| is adorable.| fell asleep on my lap.| is sitting next to me.| is so cute.| just woke up.| makes me laugh.'),'That sounds cute! What is your pet like?']


def chat():
    return line("And you?|How about you today?|How are things with you today?|How's it going?|What have you been doing lately?|Are you having a nice day?|How are you feeling now?|And how are you?|How has your day been?|How was your morning?|How is everything?|What about yourself?|And how have you been?|What's new?|What is up with you?|How are you today?", "I am doing well, thanks. How about you?")


def detail():
    return line("It was not easy at all.|I really had to work at it.|I tried for weeks.|It took a lot of effort.|I have been trying for months.|I had to try several times.|I put a lot of work into it.|It was a real challenge.|I spent hours on it.|I have been practicing for a long time.|It took me a few attempts.|I gave it everything I had.|I had to try again and again.","It sounds like you worked hard. How do you feel now?")


def pending():
    return line("I'm a little scared about tomorrow.|I'm worried about my first day.|I am not sure how things will go.|Tomorrow is my first day at work.|I am starting a new job tomorrow.|Tomorrow I start school.|I am nervous about meeting new people.|I hope it goes well.|I am anxious about the interview.|I feel nervous about the exam.|I'm worried about tomorrow.|I hope I fit in.|I am afraid nobody will like me.|I am worried about making friends.","It is normal to feel nervous. What worries you most?")


scenes=[[negative,listen],[negative,setback],[setback,relief],[support,listen],[negative,support],
        [success,plans],[success,detail],[activity,learning],[activity,detail],[activity,setback,relief],
        [mood,plans],[chat,mood],[chat,negative],[pet,shift],[names,job],[job,activity],[job,detail],
        [plans,weather],[weather,plans],[pending,negative],[pending,listen],[idea,facts],
        [names,topic],[facts,shift],[unknown,pause],[pause,repair],[repair,shift],[topic,idea],
        [unknown,shift,job],[pet,shift,plans],[support,negative,listen],[job,shift,activity]]
items=set()
for _ in range(16000):
    scene=pick(scenes)
    parts=([pick([intro,intro,names,topic])] if rng.random()<.8 else [])+scene
    if rng.random()<.38:parts=parts+[pick([repair,shift,pause])]+[pick([job,facts,plans,negative,idea,topic,chat])]
    if rng.random()<.6:parts.append(thanks)
    if rng.random()<.55:parts.append(end)
    texts=[]
    for fn in parts[:6]:
        q,a=fn()
        if a in texts[1::2][-2:]:continue
        if texts and rng.random()<.35:
            q=choose("Well, |Oh, |By the way, |Anyway, |So, |Actually, |You know, |")+(q if q.startswith('I') else q[:1].lower()+q[1:])
        texts.extend([q,a])
    if len(texts)>=4:items.add(tuple(texts))

with (root/'practice-continuity.jsonl').open('w') as f:
    for texts in sorted(items):
        f.write(json.dumps(dict(turns=[dict(role=('user','assistant')[j%2],text=t) for j,t in enumerate(texts)]))+'\n')
print(len(items))
