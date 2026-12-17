"""Historical weak labels from a command grammar. Source text is from the training directory. The paired scene is simulated, even for an archived utterance."""
import subprocess
from traces import *
from build import session
from webmeet import REV,SOURCE
from wirevm.tools.editor_scene import BOOK,INK

C='(?:'+'|'.join(INK)+')'
S='(?:'+'|'.join(BOOK['shape'])+')'
NAME=r'[a-z][a-z0-9-]*'
patterns=[
 ('shape',rf'(?:create|insert|make|add|draw|put|place|give me|show me) (?:a |an |one |another |new |a new )?(?:(?P<C>{C}) )?(?P<S>{S})(?: (?:labelled|labeled|named|called|with label) (?P<X>{NAME}(?: [a-z0-9-]+)?))?'),
 ('colour',rf'(?:set|paint|colour|make|color|turn|change|tint) (?:the )?(?P<X>{NAME})(?: box| node)?(?: to| in)? (?P<C>{C})'),
 ('background',rf'fill (?:the )?(?P<X>{NAME})(?: with)? (?P<C>{C})'),
 ('arrow',rf'(?:connect|link|draw an arrow from|add an arrow from|make a link from) (?P<X>{NAME}) (?:to|with) (?P<Y>{NAME})'),
 ('rename',rf'(?:rename|relabel|call) (?:the )?(?P<X>{NAME}) (?:to |as )?(?P<Y>{NAME})'),
 ('group',rf'group (?P<X>{NAME}) (?:and|with) (?P<Y>{NAME}) (?:as|in) (?P<Z>{NAME})'),
 ('delete',rf'(?:delete|remove|erase|take out) (?:the )?(?:box |node |shape )?(?P<X>{NAME})'),
 ('swap',rf'(?:swap|switch) (?P<X>{NAME}) (?:and|with) (?P<Y>{NAME})'),
 ('copy',rf'(?:copy|duplicate|clone) (?:the )?(?P<X>{NAME})'),
 ('clear',r'(?:clear|erase|delete|remove) (?:all|everything|the drawing|the diagram|the board|the canvas)'),
 ('history',r'(?P<op>undo|redo|reset)(?: that| it| the last change| the diagram| the canvas)?'),
 ('count',r'(?:how many|count|give me the number of) (?:the )?(?:shapes|nodes|arrows|boxes|objects|elements|items|figures|edges)(?: are there| on the board| in the diagram| do we have| are on the board)?'),
 ('inventory',r'(?:describe|summari[sz]e|list|show|walk me through|explain) (?:the |this |my |current |all )*(?:diagram|board|drawing|objects|elements)'),
 ('chart',r'(?:plot|display|build|make|draw|create|show|give me|show me|i want|i need|add|insert) (?:me )?(?:a |the )?(?:simple |vertical )?(?:bar|column) (?:chart|graph)(?: (?:of|for|showing|by) [a-z ]+)?')]
for k,expr in [('below','under|below|beneath'),('above','above|over'),('leftof','(?:to the )?left of'),('rightof','(?:to the )?right of')]:
    patterns.append((k,rf'(?:move|put|place|shift|slide) (?:the )?(?P<X>{NAME}) (?:just |directly )?(?:{expr}) (?:the )?(?P<Y>{NAME})'))
for d in ('left','right','up','down'):
    patterns.append((d,rf'(?:move|shift|nudge|push|send) (?:the )?(?P<X>{NAME})(?: to the| a bit| one step)? {d}'))
for k,expr in [('grow','bigger|larger'),('shrink','smaller')]:
    patterns.append((k,rf'(?:make|scale) (?:the )?(?P<X>{NAME}) (?:{expr})'))
rules=[(k,re.compile(expr,re.I)) for k,expr in patterns]
BANNED=set('all it this that them everything selection last image legend line arrow axis chart grid background label title text picture group both shape table graph diagram one element'.split()) | set(INK) | set(BOOK['shape'])

def extract():
    assert subprocess.check_output(['git','-C',str(SOURCE),'rev-parse','HEAD'],text=True).strip()==REV
    subprocess.run(['git','-C',str(SOURCE),'diff','--quiet','HEAD','--','syntax/train/diagram','syntax/train/drawing'],check=True)
    stats=Counter()
    seen=set()
    for domain in ('diagram','drawing'):
        for f in sorted((SOURCE/'syntax/train'/domain).glob('*.csv')):
            with f.open() as stream:
                for i,row in enumerate(csv.DictReader(stream),1):
                    stats['read.'+domain]+=1
                    text=' '.join(row['text'].split())
                    if not row['sop'] or len(text)>190 or normalized(text) in seen:
                        continue
                    body=re.sub(r"^(?:(?:i need you to|please|could you(?: please)?|will you|hey|i want you to|would you|can you|let us|now|go ahead and|quick one|i'd like you to|also|next|ok|the next thing is to)[,:]? )+",'',text,flags=re.I)
                    body=re.sub(r"[,.!? ]*(?:thanks|thank you|that would help|please|for me|i appreciate it|pls)?[.!? ]*$",'',body,flags=re.I)
                    for k,rule in rules:
                        m=rule.fullmatch(body)
                        if not m:
                            continue
                        a={k:s for k,s in m.groupdict().items() if s}
                        if k=='shape':
                            if 'X' in a: k='create'
                            if 'C' in a: k+='-colour'
                        elif k=='history':
                            k=a.pop('op').lower()
                        elif any(v.casefold() in BANNED or not (v[0].isupper() or re.fullmatch('[ron][0-9]+',v))
                                 for name,v in a.items() if name in ('X','Y','Z')):
                            break
                        seen.add(normalized(text))
                        uid=f.stem+':'+str(i)
                        stats[k]+=1
                        yield uid,lambda:session(uid,k,text,body.casefold(),a,{},'webmeet-'+domain,row['sop'])
                        break
    print(stats,flush=True)
if __name__=='__main__':
    output('webmeet',extract())
