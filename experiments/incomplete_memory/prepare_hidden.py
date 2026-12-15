"""Only prior machine values disappear. The logged next operation stays the training target."""
import os
from pathlib import Path

from states import train_data
from evidence import HERE as ORIGINAL, OUT as RAW, load, sha

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['MASKDATA'])
PLAN = sha((HERE/'protocol.md').read_bytes())


if __name__=='__main__':
    train_data(hide=True, out=OUT, here=HERE, protocol=PLAN)
