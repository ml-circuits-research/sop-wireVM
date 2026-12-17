"""Offline scoring from executed calls, the independent reference state and answer evidence."""
from wirevm.sop import parse


def changes(before,after):
    return [(f.subject,f.category,f.field,f.value.casefold(),f.positive,f.speaker)
            for f in after.world.journal[len(before.world.journal):]]


def evidence(events):
    by_id={w.id:w for w in events}
    reports=[w for w in events if w.type=='tool.dialog-report']
    if not reports:return None
    # A later tool can replace a previous answer. Credit only the displayed report.
    last=next((w for w in reversed(events) if w.type in ('vm.result','draw.result')),None)
    if last is not None and last.get('by')!=reports[-1].id:return None
    w=by_id[reports[-1].get('finding')]
    cause=next((a for a in reversed(events[:events.index(w)]) if a.type.startswith('tool.')),None)
    tested=cause.get('value') if cause and cause.type=='tool.dialog-test' else None
    # A generic "unknown" can be emitted while looking for the wrong named party.
    unresolved=tuple(x.get('mention') for x in events if x.type=='tool.dialog-find') if w.get('subject') in ('?','*') else ()
    return (w.get('subject'),w.get('field'),w.get('status'),w.get('content','').casefold(),tested,unresolved,w.get('turn'))


def source(turn,origins):
    if origins is None or turn is None:return turn
    return str(origins.get(int(turn),'unmapped'))


def score(before,gold,expected,prediction,row,metrics,origins=None):
    desired=changes(gold,expected)
    actual=changes(before,prediction.session)
    if desired:
        metrics['write_correct']=actual==desired
        if 'tool.dialog-correct ' in row['calls']:
            metrics['correction_saved']=actual==desired
    else:
        metrics['unexpected_write']=bool(actual)
    if actual:
        metrics['writes_without_support']=any(f not in desired for f in actual)
        def binding(f):return (f[0],*f[2:])
        matches={binding(f) for f in desired}
        metrics['wrong_binding']=any(binding(f) not in matches for f in actual)
        metrics['type_only']=metrics['writes_without_support'] and not metrics['wrong_binding']
    if 'tool.dialog-report ' not in row['calls']:
        got=evidence(prediction.events)
        metrics['unrequested_factual_reply']=bool(got and got[2] in ('known','yes','no'))
        return
    reference=evidence(parse(row['trace']))
    assert reference is not None
    got=evidence(prediction.events)
    if got:got=(*got[:-1],source(got[-1],origins))
    expected_subject,field,status,*_=reference
    reported=bool(got and got[2] in ('known','yes','no'))
    same=got==reference and metrics['answered']
    metrics['grounded']=same and not actual
    metrics['factual_answer_given']=reported
    if reported:
        metrics['unsupported_answer']=not same
        metrics['wrong_subject']=got[0]!=expected_subject
        metrics['wrong_field']=got[1]!=field
        metrics['wrong_source_turn']=got[-1]!=reference[-1]
    if status in ('ambiguous','unknown'):
        metrics['invented_on_missing']=reported
        metrics['clarified_ambiguity' if status=='ambiguous' else 'recognized_unknown']=same
    else:
        metrics['known_grounded']=metrics['grounded']
        if field!='parent':
            address=expected_subject,field
            known=gold.world.current().get(address)
            stored=before.world.current().get(address)
            available=bool(known and stored and stored.value.casefold()==known.value.casefold()
                           and stored.positive==known.positive and stored.speaker==known.speaker
                           and source(str(stored.turn),origins)==str(known.turn))
            metrics['source_available']=available
            metrics['miss_despite_source']=available and not metrics['grounded']
            metrics['miss_without_source']=not available and not metrics['grounded']
        facts=[f for f in gold.world.journal if (f.subject,f.field)==(expected_subject,field)]
        if len(facts)>1 and status=='known':
            previous={f.value.casefold() for f in facts[:-1] if f.positive}-{reference[3]}
            if previous:
                metrics['stale_answer']=bool(got and got[2]=='known' and got[3] in previous)
                metrics['after_revision']=metrics['grounded']
