"""E54 fixed route. Counts supply hypotheses, never session records or target text."""
from collections import defaultdict
from .. import Refused, VM, parse, schema, serialize
from ..sop import REF, STR, Wire
from ..twires import register
from . import appraisal, chat, conversation, dialogue, event_questions, feeling, focus, toolvss, utterance
from .expectations import last_event

CONTRACT = dialogue.ROOT/'schemas/tools/expect.sop'
TOOLS = schema.add_file(CONTRACT)
TYPES = {w.get('of'): w.get('to') for w in parse(CONTRACT.read_text())
         if w.type == 'core.slot' and w.get('of').startswith('tool.')}


class ExpectVM(chat.ChatVM):
    def check(self, call):
        reason = super().check(call)
        if reason or call.type not in TYPES:
            return reason
        src = self.wmem[call.get('source')]
        if src.type != TYPES[call.type] or self.origin[src.id] != (self.trace[-1].id if self.trace else 'problem'):
            return 'requires current evidence of the declared type'
        if call.type == 'tool.expect' and (self.trace or src.get('speaker') != 'user'):
            return 'requires a current user turn'

    def candidates(self, names):
        out = super().candidates([n for n in names if n not in TYPES])
        for n in names:
            if n in TYPES:
                out.extend((n, dict(source=i)) for i, w in self.wmem.items()
                           if w.type == TYPES[n] and not self.check(self.call(n, source=i)))
        return out


def install(bot, table, records):
    phrases = defaultdict(list)
    questions = defaultdict(list)
    for row in sorted(records, key=lambda r: (-int(r['conversations']), r['text'])):
        if int(row['module']) >= 120 or int(row['conversations']) < 2:
            raise ValueError('question or response outside construction support')
        t, label = row['text'], row['label']
        graph = bot.reader.read([t])[0]
        if not graph:
            raise ValueError('missing form reading')
        bot.surfaces[t] = dict(sop=graph, output=t, sentences=[graph])
        if row['kind'] == 'phrase':
            phrases[label].append(t)
        else:
            form = event_questions.question(t, parse(graph))
            # Only a question about feelings licenses an xReact slot.
            if label == 'xReact' and form and form['gap'] == 'feeling' and form['addresses'] and not form['need']:
                questions[label].append(t)
    bot.kb.update(expectations=table, phrases=dict(phrases), elicitation=dict(questions))


def expect(vm, call, src):
    sentences = conversation.clauses(vm.wmem, src)
    levels, pos, clause = last_event(sentences)
    reply, outcomes = vm.kb['expectations'].lookup(levels)
    vm.proof.update(rules=focus.boundaries(sentences, vm.kb.get('rules', ())),
                    event_position=pos, reply_tier=reply[0], outcome_tier=outcomes[0])
    ids = []
    for tier, ranked in (reply, outcomes):
        for relation, tail, support, row in ranked[:5]:
            key = 'hypothesis'+str(len(ids))
            slots = [('turn', REF, src.id), ('tier', STR, tier), ('relation', STR, relation),
                     ('support', STR, str(support)), ('row', STR, row)]
            if clause:
                slots.append(('clause', REF, clause))
            if tail:
                slots.append(('tail', STR, tail))
            vm.into_wmem(Wire(key, 'dialog.expectation', slots), call.id)
            ids.append(key)
    vm.proof['expectations'] = ids
    if ids:
        return ids
    if not levels and not any(w.get('verb') for s in sentences for w in s):
        act = next((a for a in ('bye','greet') if utterance.eligible(sentences[-1], a)), 'ack')
        return [dialogue.emit(vm, call, 'choice', group=act)]
    return [dialogue.emit(vm, call, 'missing', reason='no-evidence')]


def react(vm, call, src):
    turn = vm.wmem[src.get('turn')]
    segment = conversation.clauses(vm.wmem, turn)[vm.proof['event_position']]
    cue = appraisal.cue(segment)
    sign = 'unknown'
    if cue:
        signs = {feeling.TABLE[w]['sign'] for w in cue[1] if w in feeling.TABLE}
        if len(signs) == 1:
            sign = next(iter(signs))
    vm.proof['explicit'] = sign
    clause = vm.wmem.get(src.get('clause'))
    subject = vm.wmem.get(clause.get('subject')) if clause else None
    personal = bool(subject and subject.get('head','').casefold() in feeling.SCOPE['speaker']
                    and clause.get('form') == 'declarative' and not clause.all('negation'))
    if personal and sign == 'unknown' and src.get('relation') == 'xReact':
        reactions = [vm.wmem[k] for k in vm.proof['expectations']
                     if vm.wmem[k].get('relation') == src.get('relation') and vm.wmem[k].get('tail')]
        if reactions and reactions[0].get('tier') in ('exact','class'):
            votes = {feeling.TABLE[w.get('tail')]['sign'] for w in reactions if w.get('tail') in feeling.TABLE}
            if len(votes) == 1:
                sign = next(iter(votes))
                vm.proof['inferred_from'] = [w.get('row') for w in reactions if w.get('tail') in feeling.TABLE]
    group = {'positive':'positive', 'negative':'support'}.get(sign, 'ack')
    first = chat.fresh(vm, vm.kb['phrases'][group])
    previous = [w.get('text') for w in vm.ctxt.values() if w.type == 'dialog.ready']
    if (personal and vm.proof['explicit'] == 'unknown' and 'questions' not in vm.proof['rules']
            and vm.kb['elicitation'].get(src.get('relation')) and not (previous and '?' in previous[-1])):
        vm.into_wmem(Wire('follow', 'dialog.follow', [('source', REF, src.id), ('first', STR, first),
                                                      ('group', STR, group)]), call.id)
        return ['follow']
    return [dialogue.emit(vm, call, 'ready', group=group, text=first)]


def ask_about(vm, call, src):
    target = vm.wmem[src.get('source')]
    second = chat.fresh(vm, vm.kb['elicitation'][target.get('relation')])
    return [dialogue.emit(vm, call, 'parts', group=src.get('group'), first=src.get('first'), second=second)]


def execute(vm, call):
    fn = {'tool.expect':expect, 'tool.react-expected':react, 'tool.ask-about-expected':ask_about}[call.type]
    return fn(vm, call, vm.wmem[call.get('source')])


for name in TOOLS:
    register(name, None, execute, tier=3)


def fallback(vm, key):
    name = 'social' if vm.wmem[key].type == 'dialog.choice' else 'clarify'
    kb = dict(vm.kb, phrases=dict(vm.kb['phrases']))
    kb['phrases']['clarify'] = [t for t in kb['phrases']['clarify']
                               if chat.permitted(kb, t, vm.proof['rules'])]
    vm.kb = kb
    draft, = chat.take(vm, name, key)
    ready, = chat.take(vm, 'vary', draft)
    chat.finish(vm, ready)


def branch(bot, graphs, force_clarify=False):
    if not graphs or not all(graphs) or force_clarify:
        vm = ExpectVM(kb=bot.kb, ctxt=dict(bot.history))
        vm.load([Wire('missing','dialog.missing',[('reason',STR,'uncertified' if force_clarify else 'unread')])])
        vm.proof['rules'] = bot.kb.get('rules', ())
        fallback(vm, 'missing')
        return vm
    wires = {}
    for i, g in enumerate(graphs):
        VM(ctxt=wires, name='s'+str(i)).remember(g)
    vm = toolvss.begin(bot.kb, serialize(wires.values()), bot.index, bot.history, machine=ExpectVM)
    nodes = chat.take(vm, 'expect', next(iter(vm.wmem)))
    key = nodes[0]
    if vm.wmem[key].type != 'dialog.expectation':
        fallback(vm, key)
    else:
        ready, = chat.take(vm, 'react-expected', key)
        if vm.wmem[ready].type == 'dialog.follow':
            ready, = chat.take(vm, 'ask-about-expected', ready)
        chat.finish(vm, ready)
    return vm


def spoken(vm):
    ready = next(w for w in vm.wmem.values() if w.type == 'dialog.ready')
    row = vm.kb['certified'][ready.get('text')]
    return ready.get('text'), row['sentences']


def commit(bot, vm):
    if not vm.halted or any(w.type == 'dialog.record' for w in vm.wmem.values()):
        raise Refused('expected a completed reply without user facts')
    if next(iter(vm.wmem.values())).type == 'dialog.turn':
        dialogue.commit(vm, bot.history)
    else:
        out = serialize([vm.wmem[k] for k in vm.proof['output']])
        for w in dialogue.turn(out, bot.index+1, 'assistant'):
            bot.history[w.id] = w
    bot.kb['rules'] = vm.proof['rules']
    bot.index += 2
