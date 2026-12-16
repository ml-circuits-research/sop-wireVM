"""Compare first readings on errors discovered during editor preparation. This is a selected panel."""
from materialize import *
from gateway import save,read,key
from concurrent.futures import ThreadPoolExecutor
import sys
from accepted import append_modules,existing

SOURCE=Path(os.environ['SOPLANG_NLU_ROOT']).resolve()
STRATEGIES=['rvss','brainvss','spacy-direct']
PATH=Path(__file__).parent
def compare(texts,reader):
    out=HOME/('panel-'+reader+'-'+key(texts)[:12]+'.json.gz')
    if not out.exists():
        env=dict(os.environ,SOP_NLU_SYNTAX_PYTHON=str(Path.home()/'spacy-venv/bin/python'),SOP_NLU_SYNTAX_MODEL='en_core_web_lg')
        r=subprocess.run(['node',PATH/'reader_report.mjs',reader],input=''.join(json.dumps(s)+'\n' for s in texts),
                            text=True,capture_output=True,env=env)
        if r.returncode:raise RuntimeError(reader+' '+r.stderr[-650:])
        results=[json.loads(t) for t in r.stdout.splitlines()]
        assert [x['text'] for x in results]==texts
        save(out,results)
    results=read(out)
    print(reader,len(results),'no candidate',sum(not r['sop'] for r in results),flush=True)
    return {r['text']:r for r in results}

def outcome(scene,row,expected,syntax,parts):
    if not syntax:return 'no valid reading'
    try:
        vm=scene.begin(single(parse(syntax)),svg_version=2 if row['source'].startswith('studio-') else 1,literal_parts=parts)
        missing=[v for w in parse(row['calls']) for _,v in w.refs() if v.startswith('literal.') and v not in {a.id for a in vm.messages}]
        if missing:return 'missing '+' '.join(missing)
        for w in parse(row['calls']):vm.step(w)
        after=close(vm)
        if replace(after,previous=expected.previous)!=expected or vm.response!=row['response'] or single(vm.events)!=row['trace']:
            return 'different effect'
        return 'ok'
    except Refused as e:return 'refusal '+str(e)

def panel(observations=False):
    module='reader-observations' if observations else 'reader-cases'
    readers=['rvss'] if observations else STRATEGIES
    entries=read(HOME/'replayed-errors.json.gz')
    done={r['case_id'] for r in existing('reader-cases')}
    if observations:
        done.update(r['case_id'] for r in existing(module))
    elif done:
        raise RuntimeError('The original panel is frozen. Use --observations for new cases.')
    cx=db()
    inputs={}
    for e in entries:
        idx=e['idx']
        blob,i=cx.execute('select b.data,e.turn from example e join episode b on b.n=e.ep where e.idx=?',(idx,)).fetchone()
        scene,expected,r=initial(blob,i)
        uid=key([r['source'],r['session'],r['turn'],e['text'],r['calls']])
        if uid not in done:inputs[uid]=(e,scene,expected,r)
    texts=sorted({x[0]['text'] for x in inputs.values()})
    print('cases',len(inputs),'distinct sentences',len(texts),flush=True)
    if not texts:return
    with ThreadPoolExecutor(3) as pool:
        reads=dict(zip(readers,pool.map(lambda s:compare(texts,s),readers)))
    cols='case_id source session turn original text calls initial_error reader revision syntax original_check literal_parts_check diagnostic rejected_sop'.split()
    rows=defaultdict(list)
    rev=subprocess.check_output(['git','-C',SOURCE,'rev-parse','HEAD'],text=True).strip()
    for name in readers:
        stats=Counter()
        for uid,(e,s,expected,r) in inputs.items():
            out=reads[name][e['text']]
            syntax=out['sop']
            ordinary=outcome(s,r,expected,syntax,False)
            parts=outcome(s,r,expected,syntax,True)
            stats['original_ok']+=ordinary=='ok'
            stats['parts_ok']+=parts=='ok'
            stats['missing']+=ordinary.startswith('missing')
            stats['invalid']+=not syntax
            rejected=out['rejected'][0] if out['rejected'] else {}
            diag=json.dumps([out['error'],rejected.get('check',{}).get('findings',[])],ensure_ascii=False)
            rows[name].append([uid,r['source'],r['session'],r['turn'],r['text'],e['text'],r['calls'],e['error'],name,rev,
                         syntax.replace('\n',' '),ordinary,parts,diag,rejected.get('sop','').replace('\n',' ')])
            if 'Create the group Flint;' in e['text']:print(name,'Flint',ordinary,syntax[:180],flush=True)
        print(name,stats,flush=True)
    append_modules(module,cols,rows)
if __name__=='__main__':panel('--observations' in sys.argv)
