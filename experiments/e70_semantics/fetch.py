"""Fetch the immutable upstream qint8 encoder and tokenizer outside the Git checkouts."""
import hashlib
import urllib.request
from encode import MODEL, FILES, REVISION

URL = 'https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/'+REVISION+'/'


def main():
    MODEL.mkdir(parents=True,exist_ok=True)
    for name,digest in FILES.items():
        path = MODEL/name
        if path.exists():
            raw = path.read_bytes()
        else:
            with urllib.request.urlopen(URL+('onnx/' if name.endswith('.onnx') else '')+name,timeout=120) as stream:
                raw = stream.read()
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError('unexpected input '+name)
        if not path.exists():
            path.write_bytes(raw)
        print(name,len(raw),digest)


if __name__=='__main__':
    main()
