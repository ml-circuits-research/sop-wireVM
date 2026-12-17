"""Retired cache formats, before editor-circuits-v1."""
def fit_stream(spec,splits):
    training=spec['training']
    assert training['base_digest']==digest((HERE/'revision/dataset.json').read_text())
    h=sha256()
    counts=Counter()
    with gzip.open(WORK/'stream.csv.gz','rb') as source:
        def lines():
            for line in source:
                h.update(line)
                yield line.decode()
        ep=[]
        for row in csv.DictReader(lines(),fieldnames=training['columns']):
            flag=row['example']
            assert flag in ('context','base','alternative') and row['split'] in ('train','dev')
            assert flag=='base' or row['split']=='train'
            counts[row['split'] if flag=='base' else flag]+=1
            if row['turn']=='0' and ep:
                if ep[0]['split'] in splits:yield ep
                ep=[]
            assert int(row['turn'])==len(ep)
            if ep:
                assert (row['source'],row['session'],row['split'])==(ep[0]['source'],ep[0]['session'],ep[0]['split'])
            ep.append(row)
        if ep and ep[0]['split'] in splits:yield ep
    if h.hexdigest()!=training['stream'] or counts!=training['rows']:
        raise ValueError('Training cache does not match the frozen stream')


def dialogue_stream(spec,splits,source=WORK):
    training=spec['training']
    if CIRCUITS:
        # The parent manifest pins the original contract hashes and the stream.
        # The active schema and executable checksums are in the child manifest.
        current=specification()
        if spec!=json.loads((HERE/'references/dataset.json').read_text()):
            raise ValueError('Unexpected source for the migrated circuits')
        def contract(key,path):
            return current['files'][path]==sha256(Path(path).read_bytes()).hexdigest()
    else:
        def contract(key,path):
            return training[key]==digest(Path(path).read_text())
    if (training['base_digest']!=digest((HERE/'varied/dataset.json').read_text()) or
            not contract('contract','schemas/tools/conversation.sop')):
        raise ValueError('incompatible dialogue source')
    if STATE and (source==WORK or WORLD):
        if (training.get('input_contract')!='current-request-and-state' or
                not contract('completion','schemas/tools/completion.sop') or
                training.get('source_manifest')!=digest((HERE/'dialogue/dataset.json').read_text())):
            raise ValueError('state-only training inputs required')
    if BACKGROUNDS and source==WORK:
        if training.get('reference_parent')!=digest((HERE/'references/dataset.json').read_text()):
            raise ValueError('incorrect parent for board variation')
    if REFERENCES and (source==WORK or WORLD):
        if (training.get('parent')!=digest((HERE/'state/dataset.json').read_text()) or
                not contract('grammar','worlds/editor/references.sop') or
                not contract('references','schemas/tools/references.sop')):
            raise ValueError('changed reference contracts')
    h=sha256()
    counts=Counter()
    with gzip.open(source/'stream.csv.gz','rb') as f:
        def lines():
            for line in f:
                h.update(line)
                yield line.decode()
        ep=[]
        for row in csv.DictReader(lines(),fieldnames=training['columns']):
            if row['turn']=='0' and ep:
                if ep[0]['split'] in splits:yield ep
                ep=[]
            assert int(row['turn'])==len(ep)
            if ep:assert (row['session'],row['source'],row['split'])==(ep[0]['session'],ep[0]['source'],ep[0]['split'])
            if row['example']!='context':counts[row['split']]+=1
            ep.append(row)
        if ep and ep[0]['split'] in splits:yield ep
    if h.hexdigest()!=training['stream'] or any(counts[k]!=spec['counts'][k+'.turns'] for k in ('train','dev','test')):
        raise ValueError('mismatched mixed training stream')


def episodes(splits=('train','dev'),*,audit_all_sources=False):
    spec=specification()
    if WORLD:
        from world.pairs import sessions
        weak=spec.get('weak_labels',{})
        seen=Counter()
        for group in sessions(spec,splits):
            first=group[0]
            if first['source'] in weak and first['split']!='train':
                if len(group)!=1:raise ValueError('Review a multi-turn weak source before partitioning')
                seen[first['source'],first['split']]+=1
                if not audit_all_sources:continue
            yield group
        for name,counts in weak.items():
            for part in splits:
                if part!='train' and seen[name,part]!=counts[part]:
                    raise ValueError('Untracked weak labels in '+name)
        return
    if DIALOGUE:
        yield from dialogue_stream(spec,splits)
        return
    if VARIED and 'train' in splits:
        yield from fit_stream(spec,splits)
        splits=tuple(s for s in splits if s not in ('train','dev'))
        if not splits:return
    for domain,stamp in [('public',spec['public']),*spec['manifests'].items()]:
        space=spec['base']['space'] if domain in spec.get('base',{}).get('domains',[]) else SPACE
        d=space+'/'+domain
        assert digest((Path('dataset')/d/'manifest.csv').read_text())==stamp
        if domain=='public':
            assert [r['wire'] for r in records(d)]==[str(w) for w in PUBLIC]
            continue
        for uid,rows in groupby(records(d),key=lambda r:r['session']):
            episode=list(rows)
            if episode[0]['split'] in splits:
                assert all(int(r['turn'])==i and r['split']==episode[0]['split'] for i,r in enumerate(episode))
                yield episode
