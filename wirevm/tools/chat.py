"""Conversation tools for the third toolVSS archive. No reference reply enters this module."""
import csv
import io
import re
import numpy as np
from .. import VM,Refused,parse,schema,serialize
from ..sop import STR,REF,Wire
from ..twires import register
from . import conversation as old, dialogue, focus, moves, session, utterance

CONTRACT=dialogue.ROOT/'schemas/tools/chat.sop'
TOOLS=schema.add_file(CONTRACT)
TYPES={w.get('of'):w.get('to') for w in parse(CONTRACT.read_text()) if w.type=='core.slot'
       and w.get('of').startswith('tool.')}
PAIRABLE=('positive','support','ack','difficult','celebrate','interested','understand')
WORD=re.compile(r"[a-zA-Z]+|'[a-zA-Z]+")


def install(kb,raw):
    kb['bank']=moves.load_phrases(raw,kb['certified'])
    kb['licenses']={r['text']:r['tense'] for r in csv.DictReader(io.StringIO(raw.decode()))}
    with (dialogue.ROOT/'worlds/dialogue/persona.csv').open() as f:
        kb['persona']={r['field']:r for r in csv.DictReader(f)}
    for k,r in kb['persona'].items():
        if kb['bank']['self-'+k]!=[r['utterance']]:
            raise ValueError('persona and realization disagree')
    if not any('?' not in t for t in kb['bank']['ack']):
        raise ValueError('missing mandatory fallback')


class ChatVM(old.ConversationVM):
    event=staticmethod(utterance.event)

    def check(self,call):
        reason=super().check(call)
        if reason or call.type not in TYPES:
            return reason
        src=self.wmem[call.get('source')]
        if src.type!=TYPES[call.type] or self.origin[src.id]!=(self.trace[-1].id if self.trace else 'problem'):
            return 'needs a current result of the declared type'
        if src.type=='dialog.move' and call.type!='tool.'+focus.operation(src.get('group')):
            return 'incompatible speech move'
        return None

    def candidates(self,names):
        out=super().candidates([n for n in names if n not in TYPES])
        for name in names:
            if name in TYPES:
                for i,w in self.wmem.items():
                    if w.type==TYPES[name] and not self.check(self.call(name,source=i)):
                        out.append((name,dict(source=i)))
        return out


def permitted(kb,t,rules):
    if 'questions' in rules and '?' in t:
        return False
    if 'advice' in rules:
        if focus.WORDS['advice'] & set(moves.WORDS.findall(t.lower())):
            return False
        if 'form=imperative' in kb['certified'][t]['sop'] or utterance.C['advice_modal'] & set(moves.WORDS.findall(t.lower())):
            return False
    return True


def choices(kb,act,rules,anchor):
    return [t for t in kb['bank'][act] if permitted(kb,t,rules) and
            (not act.startswith('event-') or focus.licensed(act,kb['licenses'][t],anchor))]


def available(kb,wires,rules,anchor):
    valid={a:ts for a in kb['bank'] if utterance.eligible(wires,a)
           and (ts:=choices(kb,a,rules,anchor))}
    for a in PAIRABLE:
        reactions=[t for t in valid.get(a,()) if len(kb['certified'][t]['sentences'])==1]
        if reactions:
            for q in tuple(valid):
                if q.startswith('event-'):
                    valid['join:'+a+':'+q]=(reactions,valid[q])
    return valid


def listen(vm,call,src):
    sentences=old.clauses(vm.wmem,src)
    wires=old.members(vm,src)
    rules=focus.boundaries(sentences,vm.kb.get('rules',()))
    anchor=vm.event(sentences[-1])
    vm.proof.update(rules=rules,anchor=anchor,affect=old.observations(wires))
    options=available(vm.kb,wires,rules,anchor)
    # An intent proposal can license indirect or unpunctuated requests. The execution
    # constraints (KB fact, user limits, provenance, realization) still apply.
    proposed=vm.proof.get('intent',{}).get('action')
    if proposed and proposed not in options and proposed in vm.kb['bank']:
        permitted_forms=choices(vm.kb,proposed,rules,anchor)
        if permitted_forms:
            options[proposed]=permitted_forms
    if 'followups' in vm.kb:
        from . import followup
        candidate=followup.offer(vm,sentences)
        if candidate:
            options['event-bound']=candidate
    if 'event_questions' in vm.kb:
        from . import event_questions
        candidate=event_questions.listen(vm,sentences)
        if candidate:
            options['event-evidence']=candidate
    options['reflect']=[]
    vm.proof['options']=options
    result=[]
    for i,a in enumerate(sorted(options)):
        fields=[('group',STR,a),('turn',REF,src.id)]
        if a in ('event-bound','event-evidence'):
            fields.append(('event',REF,options[a]['event']))
        elif a.startswith(('event-','join:')):
            fields.append(('event',REF,anchor['clause']))
        key='move'+str(i)
        vm.into_wmem(Wire(key,'dialog.move',fields),call.id)
        result.append(key)
    return result


def fresh(vm,strings):
    used=[w.get('text') for w in vm.ctxt.values() if w.type=='dialog.ready']
    def recent(t):
        return next((i for i,item in enumerate(reversed(used)) if t in item),len(used))
    return max(strings,key=recent)


def reflect(vm,src):
    segment=old.clauses(vm.wmem,vm.wmem[src.get('turn')])[-1]
    subjects=[w.get('subject') for w in segment if w.get('form')=='declarative']
    if len(subjects)!=1 or not subjects[0] or vm.wmem[subjects[0]].get('head','').lower()!='i':
        raise Refused('need a first-person assertion')
    if any(w.type not in ('syntax.clause','syntax.nominal') for w in segment) or len(segment)>3:
        raise Refused('potentially ambiguous reflection')
    if focus.tokens(segment) & focus.WORDS['listener'] or sum(w.type=='syntax.clause' for w in segment)!=1:
        raise Refused('uncertain speaker change')
    surfaces=vm.kb['certified']
    original=surfaces.renderer().decode(serialize(segment))[0]
    if not re.match(r"^I(?: |')",original):
        raise Refused('unsupported viewpoint')
    # Never silently omit, add or replace a literal during detokenization.
    tokens=sorted(v.lower() for w in segment for _,v in w.strings())
    if sorted(WORD.findall(original.lower()))!=tokens:
        raise Refused('lossy render')
    text=dialogue.assertion(WORD.sub(lambda m:focus.PERSON.get(m[0].lower(),m[0]),original))
    if not surfaces.get(text):
        raise Refused('uncertified reflection')
    vm.proof['source']=[w.id for w in segment]
    return text


def speak(vm,call,src):
    group=src.get('group')
    options=vm.proof['options'][group]
    if group=='reflect':
        if vm.proof.get('binding_check',{}).get('status')=='verified':
            from . import grounded_reaction
            text=grounded_reaction.realize(vm,src)
        else:
            text=reflect(vm,src)
    elif group=='event-evidence':
        text=options['question']
        if src.get('event')!=options['event'] or vm.kb['certified'][text]['output']!=text:
            raise Refused('unverified event source or realization')
        vm.proof['elicitation']=options
    elif group=='event-bound':
        from . import followup
        text=options['text']
        if not followup.certified(vm.kb['certified'].get(text),options):
            raise Refused('uncertified event question')
        vm.proof['followup']=options
    elif group.startswith('join:'):
        return [dialogue.emit(vm,call,'parts',group=group,first=fresh(vm,options[0]),second=fresh(vm,options[1]))]
    elif group.startswith('self-'):
        if 'persona_verifier' in vm.kb:
            from . import persona_support
            persona_support.check(vm,src,group)
        fact=vm.kb['persona'][group[5:]]
        vm.proof['source']=('persona',fact['field'],fact['value'])
        text=fact['utterance']
    else:
        text=fresh(vm,options)
    return [dialogue.emit(vm,call,'ready',group=group,text=text)]


def join(vm,call,src):
    a,b=src.get('first'),src.get('second')
    surfaces=vm.kb['certified']
    text=a+' '+b
    joint={}
    seq=[surfaces[t]['sop'] for t in (a,b)]
    for n,sop in enumerate(seq):
        VM(ctxt=joint,name='part'+str(n)).remember(sop)
    surfaces[text]=dict(output=text,sop=serialize(joint.values()),sentences=seq)
    return [dialogue.emit(vm,call,'ready',group=src.get('group'),text=text)]


def consult(vm,call,src):
    row=session.lookup(vm,src)
    if not row:
        raise Refused('no supported property query')
    vm.proof['lookup']=row
    if row['status']!='found':
        return [dialogue.emit(vm,call,'missing',reason=row['status'])]
    return [dialogue.emit(vm,call,'reference',**{k:row[k] for k in ('owner','field','value','turn','clause')})]


def remind(vm,call,src):
    text=dialogue.assertion(src.get('value'))
    vm.proof['source']=(src.get('turn'),src.get('clause'),src.get('owner'),src.get('field'))
    return [dialogue.emit(vm,call,'ready',group='value',text=text)]


def recall(vm):
    ref,=take(vm,'consult',next(iter(vm.wmem)))
    if vm.wmem[ref].type!='dialog.reference':
        raise Refused('no unambiguous evidence')
    ready,=take(vm,'remind',ref)
    finish(vm,ready)


def execute(vm,call):
    fn={'tool.listen':listen,'tool.join':join,'tool.consult':consult,'tool.remind':remind}.get(call.type,speak)
    return fn(vm,call,vm.wmem[call.get('source')])


for name in TOOLS:
    register(name,None,execute,tier=3)


def take(vm,name,source):
    return vm.step(vm.call('tool.'+name,source=source))


def finish(vm,key):
    wid,=([key] if vm.wmem[key].type=='dialog.ready' else take(vm,'join',key))
    out=take(vm,'say',wid)
    vm.step(vm.call('tool.halt',answer=out[0]))


def perform(vm,act,source):
    key,=take(vm,focus.operation(act),source)
    finish(vm,key)


def rank(policy,vm):
    if 'vocab' in policy:
        from . import routing
        return routing.rank(policy,vm)
    ids,w=moves.context(vm)
    scores=(w@policy['weights'][ids].astype(np.float32))*policy['scales']+policy['bias']
    return [(str(policy['names'][i]),float(scores[i])) for i in np.argsort(-scores)]


def run(bot,base,limit,sentences):
    heard=base.fork()
    if 'intent_vocab' in bot.policy:
        from . import intent
        proposal=intent.observe(heard,bot.policy)
        if proposal:
            heard.proof['intent']=proposal
    keys=take(heard,'listen',next(iter(base.wmem)))
    options={heard.wmem[k].get('group'):k for k in keys}
    ranked=rank(bot.policy,heard)
    if 'support_vocab' in bot.policy:
        from . import intent
        ranked=intent.supported(ranked,heard,bot.policy)
    if 'tone_families' in bot.policy:
        from . import appraisal
        ranked=list(appraisal.supported(ranked,bot.policy,heard))
    if 'reaction_vocab' in bot.policy:
        from . import reaction_evidence
        ranked=reaction_evidence.prefer(ranked,heard,bot.policy)
    if 'event_questions' in bot.kb:
        from . import event_questions
        ranked=list(event_questions.rank(ranked,heard))
    if 'event-bound' in options:
        from . import followup
        ranked=followup.prefer(ranked)
    refused=[]
    guarded='guarded' in bot.policy
    recent=[w.get('text') for w in base.ctxt.values() if w.type=='dialog.ready'][-8:]
    restrict=None
    for act,score in ranked+[('scope',None),('ack',None)]:
        if not guarded and act=='scope' and score is None:
            continue
        if restrict and act not in restrict:
            continue
        vm=heard.fork()
        try:
            if act in ('@inspect','@resolve','@infer'):
                vm=base.fork()
                take(vm,act[1:],next(iter(base.wmem)))
                bot.model.solve(vm,max_steps=limit-1)
                if not vm.halted:
                    raise Refused('unfinished subroutine')
                vm.proof.update(rules=heard.proof['rules'],affect=heard.proof['affect'])
            elif act=='@consult':
                vm=base.fork()
                recall(vm)
                vm.proof.update(rules=heard.proof['rules'],affect=heard.proof['affect'])
            elif act in options:
                execution=act
                if 'binding_weights' in bot.policy:
                    from . import grounded_reaction
                    if grounded_reaction.offer(vm,bot.policy,act,recent):
                        execution='reflect'
                perform(vm,execution,options[execution])
            else:
                continue
            ready=next(w for w in vm.wmem.values() if w.type=='dialog.ready')
            text=ready.get('text')
            if not permitted(vm.kb,text,vm.proof['rules']):
                raise Refused('request violation')
            if len(vm.kb['certified'][text].get('sentences',[text]))>sentences:
                raise Refused('sentence budget')
            if len(vm.trace)>limit:
                continue
            if (guarded and score is not None and act in options and not act.startswith('self-')
                    and text in recent and act not in ('scope','clarify','ack','greet','bye')):
                # Trying an unrelated reaction to evade repetition can reverse the tone.
                # Only another licensed event question or a neutral acknowledgement can replace it.
                refused.append((act,'recent wording'))
                alternatives={k for k in options if k.startswith('event-')} if act.startswith('event-') else set()
                restrict=alternatives|{'ack','understand'}
                continue
            vm.proof.update(act=act,score=score,ranking=ranked[:5],refused=refused)
            return vm
        except Refused as e:
            refused.append((act,str(e)))
            if act.startswith('self-') and 'persona_verifier' in vm.kb:
                # A refused persona fact never authorizes a second guess about the bot.
                restrict={name for name,_ in ranked if not name.startswith('self-')}|{'scope','ack'}
            if guarded and act=='@inspect' and vm.trace and vm.trace[0].type=='tool.inspect':
                restrict={'scope','clarify'}
            if guarded and act=='@consult' and vm.proof.get('lookup',{}).get('status')=='found':
                restrict={'scope','clarify'}
    return base


def unread(bot):
    """A missing message carries no invented speaker syntax. Only store the spoken reply."""
    vm=ChatVM(kb=bot.kb,ctxt=dict(bot.history))
    vm.load([Wire('missing','dialog.missing',[('reason',STR,'unread')])])
    key,=take(vm,'clarify','missing')
    # Use only certified variants compatible with the current session's instructions.
    kb=dict(bot.kb,phrases=dict(bot.kb['phrases']))
    kb['phrases']['clarify']=[t for t in kb['phrases']['clarify'] if permitted(kb,t,kb.get('rules',()))]
    vm.kb=kb
    ready,=take(vm,'vary',key)
    finish(vm,ready)
    text=vm.wmem[ready].get('text')
    output=serialize([vm.wmem[k] for k in vm.proof['output']])
    for wire in dialogue.turn(output,bot.index+1,'assistant'):
        bot.history[wire.id]=wire
    bot.calls=list(vm.trace)
    bot.index+=2
    bot.previous=[None,output]
    bot.explanation={'act':'clarify','reason':'unread'}
    bot.evidence=None
    return dict(text=text,circuits=[output],sentences=[text],status='clarified',wires=len(parse(output)),drift=0)
