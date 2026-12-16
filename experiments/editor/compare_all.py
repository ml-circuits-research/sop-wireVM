"""Verify the identity of all requests and scores before comparing the editor-v2 test runs."""
from report import estimates, blind, add_breakdowns, B
from revision_report import results
from compare import totals
from shared import *

MODES=['wireVSS','toolVSS','toolLLM']


def tool_report(rows):
    """Counts on full requests, including refusals. A confusion row refers to the first call."""
    metrics=Counter()
    confusions=Counter()
    tools={}
    for r in rows:
        want=parse(r['target'])[0].type
        got=next(iter(r['proposed_tools']),'[none]')
        scores=r['metrics']
        assert scores['first_tool']==(want==got)
        if want!=got:
            confusions[want,got]+=1
        counts=tools.setdefault(want,Counter())
        counts['requests']+=1
        for name in ['first_tool','tool_sequence','tool_arguments','success','refusal']:
            counts[name]+=int(scores[name])
        if scores['success']:
            bucket='success'
        elif not scores['first_tool']:
            bucket='first_tool_differs'
        elif not scores['tool_sequence']:
            bucket='later_tools_differ'
        elif not scores['tool_arguments']:
            bucket='arguments_differ'
        else:
            bucket='same_program_bad_outcome'
        metrics[bucket]+=1
    assert sum(metrics.values())==len(rows)
    return dict(outcomes=metrics,by_first_tool=tools,
                first_tool_confusions=[[a,b,n] for (a,b),n in confusions.most_common()])


def aggregate():
    if not V2:raise RuntimeError('use WIREVM_EDITOR_VERSION=2')
    folder=SPEC.parent/'comparison'
    folder.mkdir(parents=True,exist_ok=True)
    meta=dict(manifest=fingerprint(),replicates=B,
              confidence='95% percentile paired bootstrap by session, conditional on the fitted weights',
              models={})
    tests={}
    panels={}
    frozen=[(i,row['source'],row['session'],row['turn'],row['text'],row['calls'])
            for i,ep in enumerate(episodes(('test',))) for row in ep]
    assert len(frozen)==specification()['counts']['test.turns']
    flags=json.loads((WORK/'wording-flags.json').read_text())
    assert flags['manifest']==fingerprint()
    assert [r[:3] for r in flags['flags']]==[list(r[1:4]) for r in frozen]
    for mode in MODES:
        summary=json.loads((WORK/(mode+'-test-report.json')).read_text())
        assert summary['manifest']==fingerprint() and summary['partition']=='test' and summary['model']==mode
        test=tests[mode]=json.loads((WORK/(mode+'-test.json')).read_text())
        panel=panels[mode]=json.loads((WORK/(mode+'-test-wording.json')).read_text())
        assert len(panel)==128 and len(test)==len(frozen)
        assert [(r['i'],r['source'],r['session'],r['turn'],r['text'],r['target']) for r in test]==frozen
        assert totals(test)==summary['counts'] and totals(panel)==summary['wording']
        assert sum('complete' in r['metrics'] for r in test)==specification()['counts']['test.sessions']
        assert sum(len(r['log']) for r in panel)==summary['timing']['panel_requests']
        meta['models'][mode]=dict(timing=summary['timing'],counts=summary['counts'],panel=summary['wording'],
            details=results(mode),tools=tool_report(test))
        add_breakdowns(test)
        add_breakdowns(panel)
        for r,flag in zip(test,flags['flags'],strict=True):
            scores=r['metrics']
            subset='novel_mask' if flag[3] else 'known_mask'
            for name in ('first_tool','tool_sequence','tool_arguments','success'):
                scores[subset+'_'+name]=scores[name]
            if 'tool.draw-layout ' in r['target']:
                group='all_nodes' if 'tool.draw-all ' in r['target'] else 'named_nodes'
                for name in ('first_tool','tool_sequence','tool_arguments','success'):
                    scores[group+'_'+name]=scores[name]
            scores['new' if r['source'].startswith('studio-') else 'original']=scores['success']
            if r['source'].startswith('studio-'):scores[r['source']]=scores['success']
            if r['turn']=='0':scores['first_turn']=scores['success']
            if 'tool.draw-layout ' in r['target'] and not r['source'].startswith('studio-'):
                scores['original_layouts']=scores['success']
    # The same user goal can lead to different dialogue lengths when a clarification is requested.
    first=panels[MODES[0]]
    assert all([(r['i'],r['style'],r['log'][0]['text']) for r in p]==
               [(r['i'],r['style'],r['log'][0]['text']) for r in first] for p in panels.values())
    intervals=dict(test=estimates(tests,MODES,731),panel=estimates(panels,MODES,732))
    blind(tests,MODES,folder)
    for filename,content in [('results',meta),('paired',intervals)]:
        (folder/(filename+'.json')).write_text(json.dumps(content,indent=2)+'\n')
    (folder/'gemma-fit.json').write_text((WORK/'gemma-fit.json').read_text().rstrip()+'\n')
    for mode,s in meta['models'].items():
        print(mode,s['counts']['success'],s['panel']['all_steps'],s['timing'])


if __name__=='__main__':aggregate()
