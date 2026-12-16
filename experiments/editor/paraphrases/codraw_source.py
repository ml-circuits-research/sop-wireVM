"""Fetch the research annotation files, retaining source credit and terms with raw data outside Git."""
from pathlib import Path
from hashlib import sha256
import os,urllib.request
ROOT=Path(os.environ['A']).parent/'codraw'
FILES=[
    ('7dpzs','codraw-icr-v2.tsv','2ef3981fa67cb8a16e9ba3165053046a38fbc29ed71aadd5a9d5c1033ea009bf'),
    ('4jtkg','README.md','55fa88052269d1b8d89f30b039b77b42195a09af6153d4cd7fdbe43a0f59ef24'),
    ('pvzhg','license.txt','a8172813e0b420ceda45d43719af596f3edb271d5964970b68c47ccdf90899e8')]
if __name__=='__main__':
    ROOT.mkdir(exist_ok=True)
    for code,name,digest in FILES:
        path=ROOT/name
        raw=path.read_bytes() if path.exists() else urllib.request.urlopen('https://osf.io/download/'+code+'/',timeout=90).read()
        assert sha256(raw).hexdigest()==digest
        if not path.exists():path.write_bytes(raw)
        print(name,len(raw),digest)
