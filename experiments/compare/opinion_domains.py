"""Describe the frozen decision rule by reference domain, with no new fitting."""
import re
from opinion import FOLDER, HERE, read, write, summary, tests

def run():
    rows=read(FOLDER/'test-rows.json')
    saved=read(FOLDER/'comparison.json')
    assert saved['ordinary']==summary(rows,lambda r:not r['extra'])
    groups=(group for panel,chunk in tests('typed','test') if not panel for group in chunk)
    for group,session in zip(groups,rows,strict=True):
        refs=(r for r in group if r.get('example')!='context')
        for row,actual in zip(refs,session,strict=True):
            assert ('module' in row)==actual['extra']
            if actual['extra']:continue
            calls=re.findall(r'^@\S+ tool\.([^\s]+)',row['calls'],re.M)
            keys={call.split('-')[0] for call in calls}
            assert len(keys)==1 and keys<={'draw','dialog'}
            actual['domain']=keys.pop()
            actual['catalog']=calls==['dialog-reply']
    results={}
    ref=read(HERE/'results/continued/typed-wireVSS-test.json')
    for domain in ('draw','dialog','catalog','dialog_outside_catalog'):
        def matches(r):
            if r['extra']:return False
            if domain=='catalog':return r['catalog']
            if domain=='dialog_outside_catalog':return r['domain']=='dialog' and not r['catalog']
            return r['domain']==domain
        results[domain]=summary(rows,matches)
        print(domain,results[domain],flush=True)
    for k in ('count','control','joint','fixed','broken','switches','eligible_rescues','eligible_harms'):
        assert saved['ordinary'][k]==results['draw'][k]+results['dialog'][k]
        assert results['dialog'][k]==results['catalog'][k]+results['dialog_outside_catalog'][k]
    assert results['catalog']['control']==ref['scores']['catalog']['success']
    assert results['draw']['count']==14959 and results['dialog']['count']==14013
    write(FOLDER/'domains.json',dict(weights=saved['weights'],gate=saved['gate'],scores=results))

if __name__=='__main__':run()
