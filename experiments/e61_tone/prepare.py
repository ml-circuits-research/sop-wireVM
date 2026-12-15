"""Prepare cached sentence readings. Publish only aggregate counts for comments."""
import hashlib,os,urllib.request
from pathlib import Path
from emotions import comments,fetch
from wirevm.reading import Readings
from wirevm.textdata import sentences

ROOT=Path(__file__).parent
WORK=Path(os.getenv('E61_WORK','../external-data/wirevm/e61'))
SOURCE='https://raw.githubusercontent.com/cjhutto/vaderSentiment/44fc044cd877310ee8278a0eadf34bcd50d41d06/'
PINS={'vaderSentiment/vader_lexicon.txt':'ec636f884f36b5de6a4d681b2f61c08c2ec90eeb440472033f3307d0d6fa8bc9',
      'LICENSE.txt':'b78925304c567623f14677bad66b8e305e7ddcaf7982c8d8411ce51c55a8bf51'}


def inputs():
    WORK.mkdir(parents=True,exist_ok=True)
    for name,digest in PINS.items():
        path=WORK/Path(name).name
        if not path.exists():
            with urllib.request.urlopen(SOURCE+name,timeout=60) as stream:
                raw=stream.read()
            if hashlib.sha256(raw).hexdigest()!=digest:
                raise ValueError(name)
            path.write_bytes(raw)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
    fetch()


if __name__=='__main__':
    inputs()
    r=Readings('rvss')
    for split in ('dev','test'):
        texts=sorted({s for _,t,_ in comments(split) for s in sentences(t)})
        print(split,len(texts),flush=True)
        print('unread',r.read(texts,jobs=11,chunk=320).count(None),flush=True)
