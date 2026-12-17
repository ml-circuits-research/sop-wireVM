"""Diagnostic only. Change one field argument after replaying the model's own earlier calls."""
from collections import defaultdict
import json
from compare import WORK, SPEC, Canvas, Session, Request, PUBLIC, records, verify, parse, fingerprint


def export_trace(path, request, outcome, after):
    vm = request.session.begin(request.syntax)
    assert request.session.dump() == Session.load(request.session.dump()).dump()
    static = [w for w in PUBLIC if w.type == 'dialog.predicate']
    lines = ['# A request from reader to result', '',
             'Replayed with the portable editor. The model chose the city. The diagnostic changes only the field argument.',
             '', request.text, '']
    def show(title, wires):
        lines.extend(['## '+title, '', '```', *(str(w) for w in wires), '```', ''])
    show('Syntax from the reader',parse(request.syntax))
    show('Current message and copyable values in the VM',vm.messages)
    show('Complete saved world at the start of this turn',request.session.dump().splitlines())
    show('Active state projected for the wire policies',vm.state)
    show('Public predicates shared across sessions',static)
    show('Executed wireVSS calls and results including the host stop',outcome.events)
    show('Same calls with the requested property supplied for diagnosis',after.events)
    show('Text input that toolLLM would receive on the same world',request.session.prompt(request.text,request.syntax).splitlines())
    path.write_text('\n'.join(lines))


def run():
    folder = SPEC.parent / 'comparison'
    mode = 'wireVSS'
    measured = json.loads((folder / (mode+'-fields.json')).read_text())
    assert measured['dataset'] == fingerprint()
    source = 'assistant/editor-reference-people-test-v1'
    cases = {(r['session'],r['turn']):r for r in records(source)}
    groups = defaultdict(list)
    for r in json.loads((WORK / (mode+'-board-demo.json')).read_text()):
        if r['source'] == 'single':
            groups[r['session']].append(r)
    n = fixed = syntax = 0
    example = []
    for group in groups.values():
        last = group[-1]
        m = last['metrics']
        if not (m['source_available'] and m['resolve_entity'] and m['tool_sequence']
                and 'field=$field.city ' in last['program'] and 'field=$field.name ' in last['target']):
            continue
        n += 1
        s = Session.start(Canvas.initial([('Client','blue'),('API','teal'),('Cache','orange')]))
        trace = []
        for r in group:
            ref = cases[r['session'],r['turn']]
            assert ref['text'] == r['text'] and ref['calls'] == r['target']
            request = Request(s, r['text'], ref['syntax'])
            outcome = verify(request,r['program'])
            assert not outcome.error and outcome.response == r['reply']
            s = outcome.session
            trace.append(dict(text=r['text'],syntax=ref['syntax'],calls=r['program'],
                              outputs=[str(w) for w in outcome.events if w.type.startswith('dialog.')],
                              reply=outcome.response))
        syntax += any(w.type=='syntax.nominal' and w.get('head')=='name' for w in parse(request.syntax))
        assert last['program'].count('field=$field.city ') == 1
        intervention = last['program'].replace('field=$field.city ', 'field=$field.name ')
        after = verify(request,intervention)
        answer = [str(w) for w in after.events if w.type=='dialog.finding']
        expected = [str(w) for w in parse(ref['trace']) if w.type=='dialog.finding']
        fixed += not after.error and answer == expected and len(answer) == 1 and after.response == ref['response']
        if not example:
            export_trace(folder/'single-person.md',request,outcome,after)
            example = dict(session=last['session'], trace=trace,
                           after_intervention=dict(result=answer,reply=after.response))
    assert n == measured['single_person']['demo']['total']['city_instead_of_name']
    report = dict(dataset=fingerprint(), model=mode, changed_argument='city -> name', cases=n,
                  reader_has_nominal_name=syntax, correct_reply_and_finding=fixed, example=example)
    (folder / (mode+'-field-replay.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(n,syntax,fixed)


if __name__ == '__main__':
    run()
