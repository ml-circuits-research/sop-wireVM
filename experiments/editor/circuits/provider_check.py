"""Score reference resolution against scenario facts supplied before the readings or tools."""
from collections import Counter
import json
from references.sessions import SIZES, make
from shared import episodes, fingerprint, initial_state, parse, simulate, WORK


def check(s,row,goal,counts,observed=None):
    after,result=observed if observed is not None else simulate(s,row)
    if not row['text'].endswith(goal.text):raise ValueError('different request')
    subject=after.world.path
    wires = {w.id:w for w in parse(result['trace'])}
    if goal.op == 'select':
        if after.world != s.world or after.scene.get(after.focus).label != goal.value:
            raise ValueError('selection or dialogue state')
        counts['selection'] += 1
        return after
    if (s.scene,s.focus) != (after.scene,after.focus):
        raise ValueError('changed drawing')
    if goal.word and goal.op not in ('choose','named'):
        binding, = (w for w in wires.values() if w.type == 'dialog.binding')
        if subject(wires[binding.get('entity')].get('key')) != goal.key:
            raise ValueError('wrong referent')
        counts['basis.'+binding.get('basis')] += 1
    if goal.op in ('write','correct'):
        fact, = [v for (key,field),v in after.world.current().items() if (subject(key),field)==(goal.key,goal.field)]
        if (fact.value,fact.turn,fact.positive) != (goal.value,s.index,True):
            raise ValueError('wrong stored fact')
        counts[goal.op] += 1
        return after
    finding, = (w for w in wires.values() if w.type == 'dialog.finding')
    if (subject(finding.get('subject')),finding.get('field')) != (goal.key,goal.field):
        raise ValueError('wrong subject or property')
    status = {'*':'ambiguous','?':'unknown'}.get(goal.key,'known')
    if finding.get('status') != status:
        raise ValueError('wrong certainty')
    if status == 'known':
        fact=s.world.current()[finding.get('subject'),goal.field]
        if (finding.get('content'),int(finding.get('turn'))) != (goal.value,fact.turn):
            raise ValueError('wrong value or source')
    elif finding.get('content') is not None:
        raise ValueError('unfounded answer')
    if status == 'ambiguous':
        choices = {k for k,field in s.world.current() if field == goal.field}
        if set(after.world.clarification[1]) != choices:
            raise ValueError('wrong clarification candidates')
    counts['answer.'+status] += 1
    counts['query.'+goal.op] += 1
    return after


def main():
    rows = Counter()
    families = Counter()
    seen = set()
    for episode in episodes(('test',)):
        first = episode[0]
        if not first['source'].startswith('talk-reference-'):continue
        i = int(first['session'].split('-')[-1])
        family,uid,goals = make('test',i)
        if uid != first['session'] or uid in seen or first['source'] != family:
            raise ValueError('invalid reference identity')
        seen.add(uid)
        s = initial_state(first)
        for goal,row in zip(goals,episode,strict=True):
            try:
                s = check(s,row,goal,rows)
            except Exception as err:
                raise ValueError((uid,row['turn'],goal,str(err))) from err
        families[family] += 1
    if len(seen) != SIZES['test']:
        raise ValueError('incomplete reference test')
    report = dict(dataset=fingerprint(),selection='supplied programs',sessions=len(seen),
                  families=families,tests=rows)
    print(report)
    (WORK/'provider-check.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()
