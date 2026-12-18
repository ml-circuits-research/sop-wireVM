"""Real CPU readings only. Keep the reader cache local to this one probe."""
import json
import os
import sys
from tempfile import TemporaryDirectory

os.environ.setdefault("SOPLANG_NLU_ROOT", "../soplang-nlu")
os.environ["SOP_NLU_RVSS_DEVICE"] = "cpu"
with TemporaryDirectory() as directory:
    os.environ["WIREVM_CACHE"] = directory
    from wirevm.reading import Readings
    reader = Readings("rvss")
    texts = json.load(sys.stdin)
    syntax = dict(zip(texts, reader.read(texts), strict=True))
    if any(not sop for sop in syntax.values()):
        raise RuntimeError([text for text, sop in syntax.items() if not sop])
    print(json.dumps({"reader": reader.cache_key, "syntax": syntax}))
