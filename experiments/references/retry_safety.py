"""Which previously refused drawing edits become incorrect changes on a retry?"""
from collections import Counter
from measure import OUT,selected,save,read,key,digest
from retries import replay
import os,sys

def inspect(stem):
    spec,folder=selected(stem)
    trace=folder/'development.jsonl'
    original={key(r):r for r in read(trace) if r['error']}
    wanted={k for k,r in original.items() if r['domain']=='draw'}
    keep={k[:2] for k in wanted}
    counts={}
    def summary(label,outcome):
        c=counts.setdefault(label,Counter())
        c['total']+=1
        c[outcome]+=1
    seen=set()
    for row in replay(dict(spec,isolate=True),int(os.getenv('WORKERS','3')),keep):
        k=tuple(row['id'])
        ref=original[k]
        assert ref['error']==row['error'] and ref['calls']==row['calls'] and k not in seen
        seen.add(k)
        if k not in wanted:continue
        if row['rejected']:
            assert not row['edit'] and not row['selection'] and not row['ok']
            outcome='rejected'
        elif row['ok']:
            assert row['boardMatches'] and row['selectionMatches']
            outcome='resolved'
        elif row['edit'] and not row['boardMatches']:outcome='wrong_objects_or_bars'
        elif row['selection'] and not row['selectionMatches']:outcome='wrong_selection'
        else:outcome='other_failure'
        summary('all',outcome)
        if ref['altered']:summary('already_different',outcome)
        else:
            summary('matching_entry',outcome)
            summary('matching_entry/'+ref['error'],outcome)
    assert wanted<=seen
    print(stem,counts['all'],counts['matching_entry'],flush=True)
    save(OUT/(stem+'-retry-safety.json'),dict(archive=spec['sha256'],trace=digest(trace),counts=counts))
if __name__=='__main__':
    for stem in sys.argv[1:]:inspect(stem)
