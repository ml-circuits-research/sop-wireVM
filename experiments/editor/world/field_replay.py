"""Diagnostic only. Change one field argument after replaying the model's own earlier calls."""
from collections import defaultdict
import json
from compare import WORK, SPEC, Canvas, Session, Request, records, verify, parse, fingerprint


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
                              outputs=[str(w) for w in outcome.events if w.type.startswith('talk.')],
                              reply=outcome.response))
        syntax += any(w.type=='syntax.nominal' and w.get('head')=='name' for w in parse(request.syntax))
        assert last['program'].count('field=$field.city ') == 1
        intervention = last['program'].replace('field=$field.city ', 'field=$field.name ')
        after = verify(request,intervention)
        answer = [str(w) for w in after.events if w.type=='talk.finding']
        expected = [str(w) for w in parse(ref['trace']) if w.type=='talk.finding']
        fixed += not after.error and answer == expected and len(answer) == 1 and after.response == ref['response']
        if not example:
            example = dict(session=last['session'], trace=trace,
                           after_intervention=dict(result=answer,reply=after.response))
    assert n == measured['single_person']['demo']['total']['city_instead_of_name']
    report = dict(dataset=fingerprint(), model=mode, changed_argument='city -> name', cases=n,
                  reader_has_nominal_name=syntax, correct_reply_and_finding=fixed, example=example)
    (folder / (mode+'-field-replay.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(n,syntax,fixed)


if __name__ == '__main__':
    run()
