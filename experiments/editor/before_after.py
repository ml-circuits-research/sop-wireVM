"""Compare each updated editor against its prior weights on identical targets and public inputs."""
from report import estimates,B
from shared import *


def paired(mode):
    assert VARIED
    versions={'base':WORK.parent/'next','varied':WORK}
    ids={'base':specification()['training']['base_digest'],'varied':fingerprint()}
    tests={}
    panels={}
    flags=json.loads((WORK/'wording-flags.json').read_text())
    assert flags['manifest']==fingerprint()
    for version,p in versions.items():
        assert json.loads((p/(mode+'-test-report.json')).read_text())['manifest']==ids[version]
        rows=json.loads((p/(mode+'-test.json')).read_text())
        for row,flag in zip(rows,flags['flags'],strict=True):
            assert [row['source'],row['session'],row['turn']]==flag[:3]
            m=row['metrics']
            score={k:m[k] for k in ('success','first_tool','board','speech','unwanted','refusal','complete',
                                     'multiple','unexpected_clear','tool_sequence','tool_arguments') if k in m}
            if flag[3]:score['novel_mask']=m['success']
            if row['source'].startswith('webmeet-'):score['webmeet']=m['success']
            if 'tool.draw-' in row['target']:score['drawing']=m['success']
            if 'tool.dialog-name' in row['target'] or 'tool.dialog-recall' in row['target']:
                score['names']=m['success']
            row['metrics']=score
        tests[version]=rows
        panels[version]=json.loads((p/(mode+'-test-wording.json')).read_text())
    a,b=panels.values()
    assert [(r['style'],r['log'][0]['text']) for r in a]==[(r['style'],r['log'][0]['text']) for r in b]
    result=dict(model=mode,manifests=ids,replicates=B,test=estimates(tests,list(versions),733),
                panel=estimates(panels,list(versions),734))
    (SPEC.parent/'comparison'/(mode+'-change.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(mode,result['test']['success'],result['panel']['all_steps'])


if __name__=='__main__':
    import sys
    for mode in sys.argv[1:]:paired(mode)
