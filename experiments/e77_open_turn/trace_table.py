"""Export the transcript, action provenance and issue revisions for every evaluation turn."""
from issue_data import BASE,WORK,save,digest,json
from fit_issues import ARMS


def export():
    report=json.loads((BASE/'execution.json').read_text())
    summaries={}
    for arm in ARMS:
        raw=(WORK/(arm+'-traces.json')).read_bytes()
        assert digest(raw)==report[arm]['sha']
        audit=json.loads(raw)
        rows=[]
        for group in ['primary','controls']:
            for r in audit[group]:
                for j,t in enumerate(r['trace']):
                    record=next((v for v in r.get('issues',[]) if v.startswith(f'@u{2*j+1}.issue ')),'')
                    rows.append([group,r['case'],r.get('mode',r.get('kind')),j,t['input'],t['output'],
                                 ' '.join(t['calls']),' '.join(t['origin'] or []),t.get('target',''),
                                 t.get('operation',''),int(r['strict'] if group=='primary' else r['passed']),record])
        summaries[arm]=save(arm.replace('_','-')+'-runs',
                            'set case scenario turn user bot calls source expected operation session_ok issue',rows)
    (BASE/'traces.json').write_text(json.dumps(summaries,indent=2)+'\n')


if __name__=='__main__':
    export()
