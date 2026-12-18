"""Read signed observation banks without mutating compare's source paths or model classes."""
from functools import partial
import json
from pathlib import Path
from types import SimpleNamespace
import numpy as np

from prepare_roles import EDITION, HERE, REF, SOURCE, RECODE, implementations, sha, verify_source
from sampling import indices


def read(file):
    return json.loads(file.read_text())


def dependencies():
    paths = [HERE / 'verify_roles.py', HERE / 'role_data.py', HERE / 'sample.py',
             REF / 'model.py', REF / 'propagation.py', REF / 'network.mjs', REF / 'propagation.mjs',
             HERE.parent / 'compare/train.py', HERE.parent / 'compare/inference.mjs',
             HERE.parent / 'compare/restore-menu.mjs',
             *(HERE.parent / 'editor' / f for f in ('wire_fit.py','bind.py','policies.py')),
             HERE / 'schemas/frames/role-observations.sop',
             *(HERE / 'worlds/frames' / f for f in ('boundary.json','effects.sop','modules.sop'))]
    return {str(p.relative_to(HERE.parents[1])):sha(p) for p in paths}


def check(path, expected):
    if sha(path) != expected:
        raise ValueError('Changed input '+str(path))


def prepared(path):
    if not __debug__:
        raise RuntimeError('Validation requires Python assertions')
    native = verify_source()
    check(path/'prepared.json',(path/'prepared.sha256').read_text().strip())
    report = read(path/'prepared.json')
    assert report['arm']=='typed-roles' and report['edition']==EDITION
    assert report['implementation']==implementations()
    check(SOURCE/'prepared.json',report['source'])
    if report['scope']=='full':
        assert report['stream']==native['stream'] and report['counts']==native['counts']
    else:
        assert report['scope']=='sample'
    check(path/'menu.json',report['menu'])
    menu = read(path/'menu.json')
    assert menu['edition']==EDITION and menu['stamps']==EDITION['stamps']
    bank = path/'bank'
    check(bank/'verified.json',report['bank'])
    stamp = read(bank/'verified.json')
    assert set(stamp['arrays'])==set(RECODE)
    assert stamp['input']==report['arrays']['wire.npz']
    for name,h in stamp['source'].items():
        check(REF/name,h)
    for name,h in stamp['arrays'].items():
        check(bank/name,h)
    check(path/'wire.npz',stamp['input'])
    assert native['dataset']==report['dataset']
    return report, menu['catalog']


def bank_arrays(path):
    with np.load(path/'wire.npz',allow_pickle=False) as f:
        raw = dict(f)
    assert str(raw['edition'])==EDITION['dataset']
    code = path/'bank'
    def load(name):
        return np.memmap(code/name,mode='r',dtype='<u4')
    return raw,load('linked').reshape(-1,3),load('starts'),load('edge').reshape(-1,2)


def schedule(raw,valid,epoch):
    # Data.order sorts on lens//8. Existing lengths keep the paired batch
    # order intact. Data.batch still uses actual augmented lengths and spans.
    from wire_fit import Data
    original = SimpleNamespace(indices=partial(indices,raw['module'],raw['weights'],raw['dev']),
                               lens=raw['source_lens'])
    return Data.order(original,valid,epoch)


def load_inputs(directory, verification):
    """CPU-only load. Pin the digest from a reviewed independent verification."""
    path = Path(directory).resolve(strict=True)
    check(path/'verification.json',verification)
    review = read(path/'verification.json')
    check(path/'prepared.json',review['prepared'])
    report,menu = prepared(path)
    if report['scope']!='full' or review['scope']!='full':
        raise ValueError('Sample banks cannot be used by the trainer')
    assert review['dependencies']==dependencies()
    raw,linked,starts,edge = bank_arrays(path)
    assert str(raw['digest'])==report['dataset']
    raw['features']=linked
    raw['indices']=partial(indices,raw['module'],raw['weights'],raw['dev'])
    roles,role = np.unique(edge[:,1],return_inverse=True)
    roles = roles.tolist()
    edges = np.stack([edge[:,0],role+1],axis=-1).astype(np.int32)
    assert roles==review['roles'] and len(edges)==review['edges']
    return SimpleNamespace(raw=raw,menu={**menu,'dataset':EDITION['dataset']},roles=roles,
                           edges=edges,offset=starts.astype(np.int64),manifest=review)


def references(directory, verification):
    """Later GPU jobs only. The caller selects its immutable directory and verification."""
    from model import References, Comparison
    import model
    if Path(model.__file__).resolve()!=REF/'model.py':
        raise ImportError('Place experiments/references first on PYTHONPATH')
    inputs = load_inputs(directory,verification)

    class RoleReferences(References):
        def __init__(self):
            self.variant,self.encoding = 'twice','linked'
            self.menu,self.roles = inputs.menu,inputs.roles
            self.offset,self.edges = inputs.offset,inputs.edges
            self.manifest = inputs.manifest
            self.schedule_inputs = {k:inputs.raw[k] for k in ('source_lens','module','weights','dev')}
            Comparison.__init__(self,self.menu,inputs.raw)

        def order(self,valid,epoch):
            return schedule(self.schedule_inputs,valid,epoch)

    return RoleReferences()
