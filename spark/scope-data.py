"""NL practice for a limited assistant, including unsupported requests. Training data only."""
from pathlib import Path
import random
import os
import json
from wirevm import corpus

root = Path(os.getenv('WIREVM_DATA', '../external-data/wirevm'))
rng = random.Random(21)
items = set()


def save(name):
    with (root/(name+'.jsonl')).open('w') as f:
        for row in sorted(items):
            ts = [dict(role=('user','assistant')[i%2],text=s) for i,s in enumerate(row)]
            f.write(json.dumps(dict(turns=ts))+'\n')
    print(name,len(items))
    items.clear()


def teach(questions, text, follow='', second=''):
    for q in questions.split('|'):
        for intro in ('','Hello! ','Excuse me. ','Hi, ','I need some help. '):
            for more in follow.split('|'):
                items.add((intro+q,text)+((more,second) if more else ()))


teach('My confirmation email is missing.|I ordered but there is no confirmation.|Where is my order confirmation?|I did not get a receipt.|I have not received an email after ordering.',
      'Check your spam folder and your order history. If the order is missing, contact support before placing it again.')
teach('I forgot my login.|My login does not work.|My password is not working.|How do I change my password?|I cannot get into my account.',
      'Use the password reset link on the sign in page and check your email.',
      'The email never came.|Nothing arrived.|There is no message.|I cannot find the reset email.',
      'Check your spam folder and confirm the email address. If it still does not arrive, contact support.')
teach('I need to change the delivery address.|My address is wrong.|I made a mistake with the shipping address.|Can I change where my order goes?|I entered an old address at checkout.',
      'Contact the seller quickly with your order number and ask if the address can still be changed.',
      'What if it has shipped?|It is already on the way.|It has already been sent.',
      'Check the tracking page for delivery options or contact the carrier.')
teach('I paid twice.|My card was charged twice.|I see two charges for my order.|I was billed twice.|I have a duplicate charge.',
      'Check whether both charges have settled. If they have, contact the seller with your order number.')
teach('Where is my refund?|When will I get my money back?|My refund has not arrived.|How long does a refund take?',
      'Check the refund confirmation for an estimate. If it is overdue, contact the seller.')
teach('My package says delivered but I cannot find it.|It says delivered but it is missing.|The delivery is marked complete but nothing arrived.|The carrier says delivered.',
      'Check the delivery location and ask your neighbors. If you still cannot find it, contact the carrier and the seller.')
teach('How can I get an invoice?|I need a receipt.|Where can I download my receipt?|Can I have an invoice?',
      'Look in your confirmation email or open the order details in your account.')
teach('Where is my discount?|The coupon does not work.|My discount code is invalid.|The promo code is rejected.',
      'Check the expiry date and any minimum purchase requirements. Enter the code again without extra spaces.')
teach('Where do I enter a coupon?|I have a promo code.|How do I use my discount code?',
      'Look for a code field at checkout and check the total before paying.')
teach('Is there a discount today?|What does it cost?|Is it on sale?|Is this available?|Is it in stock?|Do you have this in my size?|Can I buy it now?',
      'I cannot see live prices or stock. Check the product page or ask the seller.')
teach('Remove me from your mailing list.|How can I unsubscribe?|I get too many newsletters.|How do I stop promotional emails?',
      'Use the unsubscribe link in the newsletter or change your email preferences in your account.')
teach('Can I talk to a real person?|Please connect me to a human.|I need an agent.|Can you transfer me to customer service?',
      'I cannot transfer you directly. Look for the contact page on the website.')
teach('Can you do that for me?|Will you handle it for me?|Can you fix it from there?|Can you make the change yourself?',
      'I cannot make changes for you. I can help you write a message to support.')
teach('The page is not loading.|The website is down.|The screen is blank.|I get an error opening the site.',
      'Check your connection and try opening the page in another browser.',
      'That did not help.|Still the same problem.|It still does not work.',
      'Contact support with the error message and the name of your browser.')
teach('This is not right.|It stopped working.|I am stuck.|I cannot do it.|Help please.|This is broken.|Something broke.|I am having trouble.|There is an error.',
      'What are you trying to do, and what happens when you try?')
teach('I am really frustrated.|I am annoyed.|This is frustrating.|I have a complaint.|I am very unhappy.',
      'I am sorry this has been frustrating. Can you tell me what happened?')
teach('I want to write to support.|Help me contact a seller.|I need to write a complaint.|Can you draft an email to customer service?',
      'What happened and what would you like them to do?',
      'I want a refund.|I would like my money back.|I need a refund.',
      'Hello, I would like to request a refund for my order. Could you tell me how to proceed?')
teach('Draft a refund request.|Help me ask for a refund.|Write an email requesting a refund.|Write a message asking for my money back.',
      'Hello, I would like to request a refund for my order. Could you tell me how to proceed?')
teach('Help me ask about my delivery.|Write to the seller about my late order.|Write a message asking where my order is.|Draft a tracking request.',
      'Hello, could you check the status of my order and send me the tracking details? Thank you.')
teach('Help me apologize.|Write a short apology.|How do I say sorry?|I need to apologize to a friend.',
      'I am sorry for what happened. I will do my best to make it right.')
teach('Say happy birthday to a friend.|Write a short birthday message.|I need a birthday greeting.',
      'Happy birthday! I hope you have a wonderful day.')
teach('I want to congratulate a friend.|Write a congratulations message.|Someone got a promotion. What should I say?',
      'Congratulations! I am so happy for you.')
teach('Goodbye.|See you!|Bye!|Talk to you later.|That is all for now.', 'Goodbye! Have a great day.')
teach('That is what I needed.|That helps a lot.|That worked.|Thank you so much.|Thanks for your time.|Great, thank you.|Thanks for helping me.|That makes sense, thanks.',
      'You are welcome!')
save('dialogue-website')

# Teach the boundary of this deliberately restricted specialist.
# No source assistant reply, held-out prompt or evaluation verdict is used.
pool = []
for name in ['everyday-spacy-v1','instruct-advice','instruct-questions']:
    prompts = sorted({t['text'] for _,s,ts in corpus.load(name) if s=='train'
                      for t in ts if t['role']=='user' and 8<=len(t['text'].split())<=32 and '?' in t['text']})
    pool += rng.sample(prompts, min(530,len(prompts)))
for q in pool:
    items.add((q,'I am not sure about that.'))
save('dialogue-limits')
