"""Synchronous client of the portable editor. One Node worker per process, no Python executor."""
import atexit
import json
import os
from pathlib import Path
from subprocess import Popen, PIPE
from threading import RLock
from .editor_limits import LIMITS
from ..vm import Refused

ROOT = Path(__file__).resolve().parents[2]
_lock = RLock()
_process = None
_owner = None
_retired = []
_lexicons = {}


def _catalog():
    from .editor import TYPES,BOOK,DIALOGUE_TOOLS,PUBLIC,V2,DIALOGUE
    from wirevm.tools.editor_scene import INK, CAT
    from .editor_policy import CLASSES,BINS,SHAPE_FEATURES,OPS,SLOTS,mask,D
    from wirevm.tools.drawing_svg import font
    from .editor import REPLIES
    if 'talk-reference' in BOOK:
        from .role_types import from_wordnet
        BOOK={**BOOK,'talk-role-types':dict(from_wordnet())}
    # DejaVu Sans advances and kerning for ASCII scene labels. Other labels use canvas when available.
    chars=''.join(chr(c) for c in range(32,127))
    face=font(32)
    widths={c:face.getlength(c) for c in chars}
    kern={}
    for a in chars:
        for b in chars:
            dx=face.getlength(a+b)-widths[a]-widths[b]
            if dx:
                kern[a+b]=dx
    return dict(version=2 if V2 else 1,**({'literalParts':True} if os.environ.get('WIREVM_EDITOR_LITERAL_PARTS')=='1' else {}),
                **({'dialogue':sorted(DIALOGUE_TOOLS)} if DIALOGUE else {}),
                orderedRoles=V2 or os.environ.get('WIREVM_EDITOR_ORDER')=='joint',
                observations=json.loads((ROOT/'worlds/editor/observations.json').read_text()),
                shapeFeatures=sorted(SHAPE_FEATURES),public=[vars(w) for w in PUBLIC],
                replies=REPLIES,book=BOOK,cat=CAT,ink=INK,
                bins=BINS,dim=D,classes=CLASSES,ops=OPS,slots=SLOTS,domain=mask(),
                types=[{k:TYPES[op,k] for k in keys} for op,keys in zip(OPS,SLOTS)],
                **LIMITS,widths=widths,kern=kern)

def _send(op,**fields):
    retired=_retired[:]
    del _retired[:len(retired)]
    request=json.dumps(dict(op=op,release=retired,**fields),ensure_ascii=False)
    _process.stdin.write(request+'\n')
    _process.stdin.flush()
    line=_process.stdout.readline()
    if not line:raise RuntimeError('Node session worker exited unexpectedly')
    result=json.loads(line)
    if 'error' in result:raise Refused(result['error'])
    return result['value']


def request(op,**fields):
    global _process,_owner
    with _lock:
        if _owner!=os.getpid():
            _retired.clear()
            _lexicons.clear()
            _process=Popen(['node',str(ROOT/'tools/session-runtime.mjs')],stdin=PIPE,stdout=PIPE,
                           text=True,encoding='utf-8',cwd=ROOT)
            _owner=os.getpid()
            _send('configure',catalog=_catalog())
        return _send(op,**fields)


def lexicon(types):
    if types is None:return None
    with _lock:
        key=id(types)
        if key not in _lexicons:
            request('lexicon',key=str(key),types=dict(types))
            _lexicons[key]=types
        return str(key)


class Handle:
    def __init__(self,number):
        self.number=number
        self.owner=os.getpid()

    def call(self,op,**fields):
        if self.owner!=os.getpid():
            raise RuntimeError('Transfer sessions between processes with dump() and load()')
        return request(op,id=self.number,**fields)

    def __del__(self):
        if self.owner==os.getpid():
            _retired.append(self.number)


@atexit.register
def close():
    if _process and _owner==os.getpid():
        _process.stdin.close()
        _process.wait()
        _process.stdout.close()
