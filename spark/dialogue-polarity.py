"""Hold the noun 'news' out of all new user prompts. Vary adjective, subject and modifiers."""
import importlib
d=importlib.import_module('dialogue-pairs')
rng,pick,choose=d.rng,d.pick,d.choose
rng.seed(1297)
def pair():
    pos,neg=choose([('good','bad')]*4+[('great','terrible'),('wonderful','awful'),('excellent','disappointing'),('positive','negative'),('lovely','horrible'),('nice','unpleasant')])
    kind=rng.randrange(4)
    lead=pick('I|We|I|We|I|They|My friends|My parents|My colleagues|My children|My teammates|My neighbors')
    adverb=pick('|| just| recently| finally|')
    if kind<2:
        verb=pick(' got | received | had | have had | heard ')
        obj=pick('feedback|comments|reviews|things about the project|things about the trip|things about the team|reports|reactions|responses')
        if verb==' heard ':obj=pick('things|things about the party|things about the show|comments|things about my work|things about the hotel|things about the play|things about the class')
        elif obj.startswith('things'):obj='feedback'
        stem=lead+adverb+verb+pick('|some |some |')+pick('|really |very ||')
    elif kind==2:
        stem=lead+adverb+pick(' had | had | got | had ')+pick('a |a really |a very |a surprisingly ')
        obj=pick('result|review|response|reaction|surprise|score|grade')
        if pos=='excellent':pos='great'
        if neg in ('awful','unpleasant') and stem.endswith('a '):neg='terrible'
    else:
        stem=lead+adverb+' had '+pick('a |a really |a very |a pretty ')
        obj=pick('day|time|trip|visit|morning|meeting|conversation|weekend|meal|flight|week|vacation|holiday|night|start|year|month|ride|class|lesson')
        if pos=='excellent':pos='great'
        if neg in ('awful','unpleasant') and stem.endswith('a '):neg='terrible'
    end=pick('!|.| today.| yesterday.| last week.| this morning.| lately.|!')
    if ' recently ' in stem or ' just ' in stem or ' finally ' in stem or ' have had ' in stem or end==' lately.':end=pick('.|!')
    left=stem+pos+' '+obj+end
    right=stem+neg+' '+obj+end
    assert 'news' not in (left+right).lower()
    return [left,pick('That is wonderful!|That sounds great! Tell me more.|I am glad to hear that!|I am happy for you.|That sounds wonderful!')],[right,pick('I am sorry to hear that. What happened?|That sounds difficult. I am here to listen.|I am sorry to hear that.|Oh no! What happened?|That sounds frustrating. Are you okay?')]
if __name__=='__main__':d.make_pair('paired-polarity',pair,4000)
