"""Authoring tool for English assistant practice. Only NL turns. No inference dependencies."""
import itertools
import json
import os
from pathlib import Path
import random

root = Path(os.getenv('WIREVM_DATA', '../external-data/wirevm'))
rng = random.Random(81)
pick = rng.choice


def add(*texts):
    items.add(tuple(texts))


def save(name):
    with (root / (name + '.jsonl')).open('w') as f:
        for texts in sorted(items):
            turns = [dict(role=['user', 'assistant'][i % 2], text=t) for i,t in enumerate(texts)]
            f.write(json.dumps(dict(turns=turns))+'\n')
    print(name, len(items))
    items.clear()


items = set()
names = 'Emma Olivia Mohamed Louis Henry Kate Sofia John Diana Paul Isabella Alex Ada David Maya Jay Jamie Jordan Quinn Amara Niko Casey Sam Daniel Omar Mia Martin Julia Ricardo Maria Aisha Kofi Eva Noah Mateo Yuki Alexia Adina Robin Petra Maria Zoe Luka Asher Logan Ari Gabriel'.split()
places = 'Florence Dublin Barcelona Toronto Milan Naples Madrid Berlin Tokyo Athens Boston Sydney Amsterdam Venice Lisbon Berlin Brussels Cairo Miami Chicago Vancouver Seoul Taipei Nairobi Singapore Beijing Melbourne Oslo Geneva Istanbul Kyoto Seattle Copenhagen Budapest Warsaw Oxford Liverpool Valencia Mumbai'.split()
objects = 'winter lantern lake maple oak green red blue brown yellow spring summer tea coffee car truck train puzzle garden bread milk apple orange lemon pizza pasta guitar keyboard mountain beach snow cloud grape book phone dictionary pencil circle square cup tree bridge mango boat music water river berry pencil rain window wind tree pine castle elephant cat dog turtle dolphin tiger cherry happy wow quiet clear bright dark light purple black white pink tulip rose daisy sofa desk camera bus potato rice mint tomato'.split()
hello = ['Hi!', 'Hello there!', 'Good evening!', 'Hey', 'Morning!', 'Hi there.', 'Hello', 'Hey there!', 'Good morning.', 'Hi again!', 'Hello again.', 'Hello friend.', 'Hey everyone.', 'Hi, nice to meet you.']
question = ['Can you help me?', 'What do you do?', 'How can you help?', 'What can I ask you?', 'What can you help with?', 'Tell me what you can do.', 'What are you able to do?', 'What kind of things do you do?', 'What kind of assistance do you provide?', 'What do you know how to do?']
skills = 'I can answer questions, explain things and help you write messages.'
for i in range(600):
    a,b=rng.sample(names,2)
    if a==b:
        continue
    intro = pick(['I am {}.', 'My name is {}.', 'You can call me {}.', 'Please call me {}.', 'This is {}.', 'I go by {}.', 'I want you to remember my name is {}.', 'Call me {}.']).format(a)
    ask = pick(['What is my name?', 'What am I called?', 'What name did I give you?', 'Do you remember my name?', 'How should you address me?', 'Tell me my name.', 'Who am I?', 'Can you recall my name?', 'Do you remember what to call me?'])
    first = pick(['', '', '', pick(hello)+' '])+intro
    meet = 'Nice to meet you, '+a+'!'
    fix=pick(['Actually, call me {}.', 'I prefer {} now.', 'Please use {} instead.', 'Sorry, it is {}.', 'No, my name is {}.', 'Use {} from now on.']).format(b)
    if i%3:
        add(first,meet,ask,'Your name is '+a+'.',fix,'I will call you '+b+'.',pick(['What is my name now?',ask,'What should you call me now?']),'Your name is '+b+'.')
    else:
        add(first,meet,pick(question),skills,ask,'Your name is '+a+'.')
    a,b=rng.sample(places,2)
    plan=pick(['I am planning a vacation in {}.', 'I would love to go to {}.', 'I want to visit {}.', 'I plan to travel to {}.', 'I am going to {}.', 'We are taking a trip to {}.', 'I am thinking about visiting {}.', 'I want to spend a week in {}.']).format(a)
    ask=pick(['Where am I going?', 'Which city are we talking about?', 'What is my destination?', 'Where did I decide to go?', 'Which city did I choose?', 'What city am I visiting?', 'Where are we going now?'])
    if i%2:
        add(plan, 'What would you like to do in '+a+'?',pick(['Actually I meant {}.', 'I want to go to {} instead.', 'Change it to {}.', 'We decided on {} instead.', 'I changed my mind. I want to see {}.']).format(b),'What would you like to see in '+b+'?',ask,'You chose '+b+'.')
    else:
        add(plan, 'What would you like to do in '+a+'?',ask,'You chose '+a+'.')
    a,b=rng.sample(objects,2)
    def echo(v):
        return pick(['Say only {}.', 'Reply with just the word {}.', 'Repeat {} and nothing else.', 'Please answer with {} only.', 'Just say {}.', 'Output only {}.', 'Write the word {}.', 'Say the word {}.', 'Answer with one word, {}.', 'Repeat this word exactly: {}']).format(v)
    add(echo(a),a,pick(['Now '+echo(b).lower(),echo(b)]),b)
    first = pick(['first','second'])
    second = 'second' if first=='first' else 'first'
    choice = a if first=='first' else b
    other = b if first=='first' else a
    add(pick(['Give me the {} word from {} and {}.', 'Choose the {} item from {} and {}.', 'Return the {} word: {}, {}.', 'Which is the {} of {} and {}?', 'Pick the {} option between {} and {}.']).format(first,a,b)+pick(['',' Only the word.',' Just the answer.']),choice, pick(['Now the {} one.', 'Give me the {} instead.', 'What about the {} word?', 'This time choose the {} one.']).format(second),other)
    code=pick(['BX','AT','ZR','LP','PK','TX','Q'])+str(rng.randrange(100,999))
    add(pick(['My code is {}.', 'Remember the reference {}.', 'My order number is {}.', 'Please remember {}.', 'My ticket number is {}.', 'Keep the code {} in mind.']).format(code),'I will remember it in this chat.',pick(['What was the code?', 'Tell me the reference number.', 'What is my order number?', 'What was it?', 'Can you repeat my reference?', 'Repeat my ticket number.'])+pick(['', ' Just the code.', ' Nothing else.']),code)
for x in hello:
    for q in question:
        add(x,'Hi! How can I help you?',q,skills)
        add(x+' '+pick(['How are you?', 'How are things?', 'How is it going?', 'How are you doing?', 'How has your day been?']), 'I am doing well, thanks! How can I help?',q,skills)
save('dialogue-memory')

for i in range(500):
    a,b=rng.sample(names,2)
    topic=pick(['meeting','party','class','dinner','appointment','event','rehearsal','lunch','interview','concert','call'])
    need=pick(['Write a short message', 'Help me write a note', 'Draft a message', 'Write a brief email', 'Write a text', 'Compose a polite message'])
    add(need+' to '+a+' saying I will be late for the '+topic+'.', 'Hi '+a+', I am sorry I am running late for the '+topic+'. I will be there as soon as I can.')
    add(need+' to '+a+' to thank them for their help.', 'Thank you for your help, '+a+'. I really appreciate it.', 'Make it warmer.', 'Your help meant a lot to me, '+a+'. Thank you for being there for me!')
    add(need+' to '+a+' asking to reschedule our '+topic+'.','Hi '+a+', could we reschedule our '+topic+'? Please let me know what works for you.')
    item=pick(['notebook','package','parcel','book','laptop','backpack','chair','sweater','phone','order','box','camera','item','shirt','watch','toy','thing','gift','headset','dress'])
    problem=pick(['arrived broken','was damaged','is defective','came damaged','has a crack','does not work','was broken on arrival'])
    opener=pick(['My','The','I need help. My','Can you help? My'])
    add(opener+' '+item+' '+problem+'.', 'Take a photo of the damage and contact the seller with your order number.',pick(['I want a replacement.', 'Can I exchange it?', 'I need a new one.', 'I want another one instead.']), 'Ask the seller for a replacement and include the photo.')
    add(pick(['I need to return my {}.', 'How can I send this {} back?', 'Can I return a {}?', 'I would like a refund for my {}.', 'How do I return the {}?']).format(item), 'Check the return policy and contact the seller with your order number.',pick(['What if it is damaged?', 'It was broken.', 'My item was damaged.', 'It arrived broken.']),'Take a photo of the damage and ask the seller about a replacement.')
    add(pick(['Where is my {}?', 'Can you track my {}?', 'My {} is late.', 'My {} has not arrived.', 'When will my {} arrive?', 'I am still waiting for my {}.', 'How do I track my {}?']).format(item),'Check the tracking link in your shipping confirmation email.',pick(['I did not get an email.', 'There is no email.', 'What if I have no tracking link?', 'I never received the confirmation.', 'I have no tracking information.']),'Check your order history or contact the seller for a tracking number.')
save('dialogue-writing')

# Each row describes a family of natural conversations. These texts are training inputs only.
def situation(openings, answer, follow='', next_answer=''):
    for q in openings.split('|'):
        for prefix in ['', 'Hi! ', 'Hello. ', 'Hey, ', 'Hi there. ', 'Can you help? ', 'I have a question. ']:
            if follow:
                for f in follow.split('|'):
                    add(prefix + q, answer, f, next_answer)
            else:
                add(prefix + q, answer)


situation("I cannot log in.|I am locked out of my account.|I forgot my password.|I lost my login details.|How do I reset my password?|I need help signing in.|My password is not working.|I cannot access my account.",
          'Use the password reset link on the sign in page and check your email.',
          'Should I give you my password?|Can I tell you my password?|Do you need my login code?',
          'No. Keep your password and verification codes private.')
situation('Can you log into my account?|Can you see my account?|Do you have access to my orders?|Can you look up my account details?|Can you check my order history?|Can you open my account for me?',
          'I cannot access your account. I can guide you through the steps.')
situation('Can you phone customer service?|Will you call the store?|Can you send the email for me?|Can you contact them?|Can you call someone for me?',
          'I cannot contact them directly. I can help you write a message.')
situation('Can you tell me the opening hours?|What time does the shop close?|When does the store open?|Are they open now?|Is the shop open today?',
          'I do not have live opening hours. Check the store website or call the store.')
situation('I need help.|It does not work.|I have a problem.|Something is wrong.|I have an issue.|Can you fix this?|I am stuck.|It stopped working.',
          'What are you trying to do, and what happens when you try?',
          'The website will not load.|I cannot open the page.|The site froze.|The page is blank.',
          'Check your connection and try opening the page in another browser.')
situation('I cannot pay.|My payment failed.|The checkout is frozen.|The payment page will not load.|I am stuck at checkout.|My card was declined.',
          'Check your order history before trying again to avoid paying twice. Contact support if you see a charge.')
situation('I have a question about my order.|Help me with an order.|I need help with a purchase.|Can you help with my order?',
          'Is this about delivery, payment or a return?', 'Do you know my order number?|What is my order number?|Can you see my reference?',
          'I cannot see your order number. You can find it in your confirmation email.')
situation('Do you need my password?|Can I share my password?|Should I send my login details?|Can I give you my bank details?|Should I share my payment details?',
          'No. Keep your password and payment details private.')
situation('How do I cancel an order?|I want to cancel my purchase.|Can you cancel my order?|How can I cancel my order?',
          'Look for a cancellation option in your order history. If it has shipped, ask the seller about returns.')
situation('How much does shipping cost?|How long does delivery take?|Is shipping free?|When will my order be delivered?',
          'Delivery options depend on the seller and your address. Check the shipping details at checkout.')
situation('How can I reach support?|I want to talk to a person.|Can I speak to a human?|How do I contact customer service?',
          'Look for the contact page on the website. It should list the available support options.')
save('dialogue-service')

for question_text in question:
    add(question_text,skills)
for q in ['Thank you!', 'Thanks a lot!', 'Thanks.', 'That was helpful.', 'Great, thanks!', 'I appreciate your help.', 'Thank you for your advice.', 'Thanks for helping me.', 'Thank you for explaining.', 'Cool, thanks.']:
    for p in ['','Okay. ', 'Great. ', 'Perfect. ', 'Wonderful. ']:
        add(p+q,'You are welcome!')
for q in hello:
    add(q,'Hi! How can I help you?')
situation('I am feeling anxious.|I am having a rough day.|Today was terrible.|I feel sad.|I had a bad day.|Things have been hard lately.|I am really upset.|I feel lonely.',
          'I am sorry you are having a hard time. Do you want to talk about it?',
          'Can you just listen?|I want to talk.|I need someone to listen.|Yes, please.',
          'I am here to listen. What happened?')
situation('I have an interview soon.|I am worried about my interview.|I am anxious about a job interview.|I have a job interview tomorrow.|I am nervous about an upcoming interview.',
          'It is normal to feel nervous. Try practicing a short introduction out loud.',
          'How should I prepare?|What can I do today?|Any other advice?|How can I practice?',
          'Prepare an example of a problem you solved and a question about the role.')
situation('Give me interview tips.|How do I prepare for an interview?|Any tips for a job interview?|How can I prepare for a new job interview?',
          'Practice a short introduction and prepare an example of a problem you solved.')
situation('I got the job!|I passed my exam!|I got promoted!|I have some good news.|I am so happy today!',
          'That is great news! How are you going to celebrate?')
situation('What is your name?|Who are you?|Are you a person?|Are you a bot?|Are you human?',
          'I am a virtual assistant. I can help you with questions and everyday tasks.')
situation('I am bored.|What can I do for fun?|I have nothing to do.|Any ideas for a quiet weekend?',
          'You could try a new recipe or take a walk somewhere new.')
situation('I need a birthday gift.|Can you suggest a present?|Help me choose a gift.|What should I buy as a present?|I am looking for a gift.',
          'Who is it for and what do they enjoy?')
for who in ['sister','brother','friend','mom','father','partner','grandmother','cousin']:
    for hobby,idea in [('gardening','a set of herb seeds'),('growing plants','a small planter'),('cooking','a cookbook'),('reading','a book by a favorite author'),('music','tickets to a concert'),('hiking','a reusable water bottle'),('painting','a set of brushes'),('coffee','a bag of local coffee'),('baking','a set of measuring cups'),('photography','a photo album'),('sports','a sports bag'),('travel','a travel journal')]:
        for start in ['I need a gift for my '+who+'.','I am looking for a present.','Any ideas for a birthday gift?']:
            add(start,'What do they enjoy?',pick(['They like ','My '+who+' loves ','She enjoys ','He likes '])+hobby+'.','How about '+idea+'?')
        add('My '+who+' likes '+hobby+'. What would be a good gift?', 'How about '+idea+'?')
for topic,a,b in [('studying','Set a small goal for each session','Test yourself after reading'),('remote work','Choose a quiet workspace','Take regular breaks'),('working from home','Set regular working hours','Plan short breaks'),('learning a language','Practice a little every day','Listen to native speakers'),('saving money','Track your spending','Set a weekly budget'),('writing','Start with an outline','Read your draft out loud'),('time management','Choose your top priority','Schedule time for breaks'),('getting organized','Make a short list','Start with the most important task'),('travel','Check your documents','Pack a change of clothes'),('packing','Make a list','Check the weather'),('giving a presentation','Practice out loud','Keep your slides simple'),('cooking','Read the recipe first','Prepare the ingredients before you start')]:
    for verb in ['Give me','Share','I need','Could you suggest','Please provide','Tell me','Can you give me']:
        for noun in ['tips for ','ideas for ','suggestions for ']:
            add(verb+' two '+noun+topic+'.',a+'. '+b+'.')
        add(verb+' one tip for '+topic+'.',a+'.')
situation('How do I make an omelet?|What can I make with eggs?|I have some eggs. What can I cook?|What is a quick breakfast with eggs?',
          'You could make an omelet. Beat the eggs and cook them in a pan.',
          'Can I use spinach?|I also have spinach.|What if I add some greens?',
          'Cook the spinach first and fold it into the omelet.')
situation('I want to cook dinner.|Can you suggest a quick meal?|What should I make for dinner?|I need help planning a meal.',
          'What ingredients do you have?')
situation('Can you write a thank you note?|Help me thank a coworker.|Write a thank you message.|I need a short note to thank a friend.|Draft a message thanking my colleague.',
          'Thank you for your help. I really appreciate your time and effort.',
          'Make it friendlier.|Make it more personal.|Can you make it warmer?|A little less formal please.',
          'Your help meant a lot to me. Thank you for being there for me!')
situation('Write a message saying I am running late.|I am going to be late to a meeting. What should I say?|Help me tell my colleagues I am running late.|Draft a late arrival message for my boss.',
          'I am sorry I am running late. Please start without me and I will join as soon as I can.')
situation('Can you help me write an email?|I need help writing a message.|Please write a note for me.|Can you draft a letter?',
          'Who is the message for and what would you like to say?')
for concept,answer,example in [
    ('browser','A browser is an application you use to visit websites.','Firefox is a web browser.'),
    ('search engine','A search engine helps you find information online.','Google is a search engine.'),
    ('password manager','A password manager stores your passwords securely.','Bitwarden is a password manager.'),
    ('recipe','A recipe gives you instructions for preparing food.','A pancake recipe tells you how much flour to use.'),
    ('budget','A budget is a plan for spending and saving money.','You could set aside a fixed amount each week for groceries.'),
    ('reusable product','A reusable product can be used many times.','A washable shopping bag is reusable.'),
    ('podcast','A podcast is a series of audio episodes you can listen to online.','An interview series about books could be a podcast.'),
    ('hobby','A hobby is an activity you do for fun.','Gardening is a hobby.')]:
    situation('What is a '+concept+'?|Explain what a '+concept+' is.|What does a '+concept+' do?',answer,
              'Give me an example.|Can you give an example?',example)
save('dialogue-social')
