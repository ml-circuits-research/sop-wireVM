"""Synchronous client of the portable editor. One Node worker per process, no Python executor."""
import atexit
import json
import os
from pathlib import Path
from subprocess import Popen, PIPE
from threading import RLock
from zipfile import ZipFile
from ..vm import Refused

ROOT = Path(__file__).resolve().parents[2]
_lock = RLock()
_process = None
_owner = None
_retired = []
_lexicons = {}


def _catalog():
    from .editor import PUBLIC, DIALOGUE_TOOLS, TYPES, BOOK, V2, DIALOGUE, REPLIES
    from ..schema import PARAMS
    folder = ROOT/'models/editor'
    if DIALOGUE:
        folder /= 'references' if 'talk-reference' in BOOK else 'state' if os.getenv('WIREVM_EDITOR_STATE')=='1' else 'dialogue'
    elif V2:
        folder /= 'revision'
    with ZipFile(folder/'catalog.zip') as bundle:
        c=json.loads(bundle.read('catalog.json'))
    # The live SOP contracts also drive teaching a new operation before a model is packaged.
    from .editor_policy import OPS
    ops=OPS
    if 'talk-reference' in BOOK:
        with ZipFile(folder/'typed'/'catalog.zip') as bundle:
            deployed=json.loads(bundle.read('catalog.json'))
        BOOK={**BOOK,'talk-role-types':deployed['book']['talk-role-types']}
    c.update(ops=ops,public=[vars(w) for w in PUBLIC],book=BOOK,replies=REPLIES)
    c['slots']=[[k for k,_ in PARAMS[op]] if op else [] for op in ops]
    c['types']=[{k:TYPES[op,k] for k in keys} for op,keys in zip(ops,c['slots'])]
    if DIALOGUE:c['dialogue']=sorted(DIALOGUE_TOOLS)
    return c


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
