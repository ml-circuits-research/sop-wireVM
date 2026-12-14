"""Practice short anaphoric follow-ups and corrections through NL dialogue. No templates at inference."""
import json
import os
from pathlib import Path
import random
from wirevm import corpus

rng=random.Random(841)
root=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))
rows=set()
def save(name):
    with (root/(name+'.jsonl')).open('w') as f:
        for row in sorted(rows):
            msgs=[dict(role=('user','assistant')[i%2],text=t) for i,t in enumerate(row)]
            f.write(json.dumps(dict(turns=msgs))+'\n')
    print(name,len(rows))
    rows.clear()


# Match a training family by a fragment of its authored response, offline only.
families={
 'spam folder and confirm': 'Contact support and explain that the password reset email has not arrived.',
 'password reset link': 'Check your spam folder and confirm the email address. If it still does not arrive, contact support.',
 'expiry date': 'Contact the seller with the code and the error message.',
 'connection and try opening': 'Contact support with the error message and the name of your browser.',
 'delivery location': 'Ask the seller and the carrier to investigate the missing package.',
 'tracking link in your': 'Check your order history or contact the seller for a tracking number.',
 'order history before trying': 'Contact support and ask them to check the payment before trying again.',
 'delivery address': 'Check the tracking page for delivery options or contact the carrier.',
 'unsubscribe link': 'Contact the sender and ask to be removed from the list.',
 'refund confirmation': 'Contact the seller with the refund date and your order number.',
 'address can still be changed': 'Check the tracking page for delivery options or contact the carrier.',
 'ask the seller for a replacement': 'Ask the seller about a refund under the return policy.',
}
another=['That did not work.', 'I tried it.', 'Nothing changed.', 'Any other suggestions?',
         'What next?', 'I already did that.', 'Still no luck.', 'It is still happening.',
         'Same problem here.', 'That failed.', 'What else could I do?', 'I tried that and it did not help.',
         'Still no change.', 'That got me nowhere.', 'It is just the same.']
thanks=['Much appreciated.', 'Thanks, I understand now.', 'That was useful.', 'Great. Thanks a lot.',
        'All right, thank you.', 'Cheers!', 'That did it. Thanks!', 'Thank you for explaining that.',
        'Got it, thanks!', 'Ok thanks.', 'Excellent. That helps.', 'Thank you, that is clear.']
secrets=['Do I need to post the password?', 'Should I type my credentials here?', 'Want my login password?',
         'Can I tell you my password now?', 'I can send you my password.', 'Can I give you the verification code?',
         'Do I paste the login code here?', 'Do you need to know my password?', 'Is it okay to share my password?']
pool=[]
for name in ('dialogue-website','dialogue-service','dialogue-writing','dialogue-social','dialogue-memory'):
    for _,split,ts in corpus.load(name):
        if split!='train': continue
        texts=tuple(t['text'] for t in ts)
        pool.append(texts)
        for i in range(1,len(texts),2):
            answer=texts[i].lower()
            q=texts[:i+1]
            if i==1 and rng.random()<.12 and '?' not in answer:
                rows.add(q+(rng.choice(thanks),'You are welcome!'))
            for frag,next_reply in families.items():
                if frag in answer and (name!='dialogue-writing' or rng.random()<.16):
                    for _ in range(2):
                        rows.add(q+(rng.choice(another),next_reply))
            if 'password reset' in answer or 'spam folder and confirm' in answer:
                rows.add(q+(rng.choice(secrets),'No. Keep your password and verification codes private.'))
            if 'i will remember it' in answer and len(texts)>=4:
                code=texts[3]
                query=rng.choice(['Give me the identifier.', 'Repeat the number only.', 'What did I tell you to remember?',
                                  'What was the reference again?', 'Please repeat just the reference.', 'Remind me of the code.'])
                new=rng.choice(['WW','CA','DM','BK','NA','EJ','LZ'])+str(rng.randint(110,999))
                correction=rng.choice(['Actually it is {}.', 'Correction. Use {} instead.', 'No, my reference is {}.',
                                       'That is wrong. It should be {}.', 'Sorry I meant {}.']).format(new)
                rows.add(q+(query,code,correction,'I will use the new reference.',rng.choice([
                    'Which code should I use?', 'What is the new reference?', 'What is it now?', 'Repeat the updated number.',query]),new))
            if i==1 and 'nice to meet you' in answer and len(texts)>3 and texts[3].startswith('Your name'):
                helper=rng.choice(['Can you help with writing?', 'Can you help me draft a letter?', 'Can you write a message?'])
                rows.add(q+(helper,'Who is the message for and what would you like to say?',texts[2],texts[3]))
save('dialogue-follow')
