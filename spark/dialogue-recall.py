"""Transfer, correction and selection across intervening social turns."""
import importlib
d=importlib.import_module('dialogue-pairs')
rng,pick,choose=d.rng,d.pick,d.choose
rng.seed(5273)

def value(kind):
    if kind=='word':return pick('tree|paper|light|road|moon|shark|yellow|river|grass|tea|toy|clock|water|beach|peach|red|storm|horse|red|car|glass|ribbon|white|snow|wind|duck|coffee|box|lake|boat|music|table|fruit|bread|home|house|dinner|math|ring|ocean|door|wood|wool|silk|copper|summer|game|bottle|hand|dog|cat|clay|bird|pumpkin|rock|sun|earth|city|apple|cloud|bell|tea|key|fox|salt|lemon|olive|dream|chair|mirror|snake|garden|photo|sand|leather|egg|rain|green|winter|mountain|skin|cheese|milk|hair|floor|orange|film|power|fork|book|class|train|plant|metal|bear|wall|fish|card|blue|tool|school|rainbow|castle|heaven|star|flower|heart|soup|diamond|bridge|cold|night|cake')
    if kind=='code':return ''.join(rng.choices('ABCDEFGHJKLMNPQRSTVWXYZ',k=2))+str(rng.randrange(101,999))
    return (choose('b c d f g h j k l m n p r s t v w z'.split())+pick('e|a|o|ia|i|u|ai|ie')+choose('b d f g k l m n p r s t v'.split())+pick('a|o|e|ie|ia|in|en|on|el|or|us|is|ea')).title()

def intro(k,x):
    s=pick({'word':'Keep the word |The word is |I have chosen the word |Remember my word |My word today is |I would like you to remember |I want you to remember the word |Please store the word ','code':'Remember my code |My code is |I have the number |Keep this code in mind. |Here is my reference |My ticket code is |My number is |Save this reference for me. |My reference today is ','name':'You can call me |My name is |Please use the name |Just call me |My friends call me |The name I use is |I usually go by |I am called |I want you to call me '}[k])
    return s+x+pick('.|!|. Please remember it.|. Remember that.|. Keep that in mind.')

def ask(k):
    thing=pick(dict(name='my name|the name|my current name|my new name|what you call me',code='my code|the code|the number|my reference|the current code|my number|the latest code',word='my word|the word|the current word|the word I chose|my last word|the latest word')[k])
    return pick('What is '+thing+'?|Do you remember '+thing+'?|What was '+thing+'?|Give me '+thing+'.|Tell me '+thing+'.|What did I ask you to remember?|Which '+k+' did I give you?|Repeat '+thing+'.|Can you tell me '+thing+'?|Can you repeat '+thing+'?|What did I give you earlier?')+pick(' Just the '+k+'.| Only that.| No explanation.| Nothing else.| One word.| Just that.| Just one word.| '+k.capitalize()+' only.| Only the '+k+'.| No other words.|')

def pair():
    kind=choose(['name','code','word'])
    a,b=value(kind),value(kind)
    while a==b:b=value(kind)
    between=list(d.small() if rng.random()<.7 else d.medium())
    ack=pick('I will remember it in this chat.|I will remember that.|Okay, I will remember it.') if kind!='name' else pick('Nice to meet you!|I will remember your name.|Good to meet you!')
    mode=rng.randrange(6)
    q=ask(kind)
    if mode==0:
        name,code=value('name'),value('code')
        h=[pick('My name is |Call me |I am |Please call me ')+name+pick(' and my code is |. My reference is |. I have the code |. The number is ')+code+'.',ack if kind!='name' else 'I will remember that.']
        if rng.random()<.7:h+=between
        def query(k):return pick('Only my |Tell me my |Give me just my |Repeat my |Return only the |Now give me the |Just the |Write my ')+k+pick('.| please.| only.| and nothing else.')
        return h+[query('name'),name],h+[query('code'),code]
    if mode==1:
        h=between+[intro(kind,a),ack]
        change=pick('Use |I meant |Sorry, make that |Actually I want |It should be |Change that to |Replace it with |I meant to say |Now it is |From now on use ')+b+'.'
        return h+[change,'I will use the new '+kind+'.',q,b],h+[pick('Keep the original '+kind+'.|No change after all.|Please keep the same '+kind+'.|Do not change it.'),'I will keep it.',q,a]
    if mode==2:
        h=[intro(kind,a),ack]+between
        s=pick('Actually it is |Use |Make it |My new '+kind+' is |Please change that to |I made a mistake. It is |From now on it is |I meant |Sorry, I meant |Use this instead. ')
        return h+[s+b+'.','I will use the new '+kind+'.',q,b],h+[q,a]
    if mode==3:
        h=[intro(kind,a),ack]
        r=pick('Please give me only |Reply with |Now just say |Please return only |Repeat |Please write |Just give me |Respond with only |I want only |Say only ')+b+pick('.|. Nothing else.|. No more words.')
        return h+between+[q,a],h+between+[r,b]
    state=rng.getstate()
    first=intro(kind,a)
    rng.setstate(state)
    second=intro(kind,b)
    ending=between+[q]
    return [first,ack]+ending+[a],[second,ack]+ending+[b]

if __name__=='__main__':
    d.make_pair('paired-recall',pair,4100)
