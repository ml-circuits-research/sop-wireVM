"""Rebuild any E63 model from the E60 release and two small supplements."""
import argparse
import hashlib
from pathlib import Path
from experiments.e62_context.assemble_context import build as base

ROOT=Path(__file__).resolve().parent


def build(scoped=False,separate=False):
    source=ROOT/'nonfinite' if separate else ROOT/'main_clause' if scoped else ROOT
    return base(supplement=source/'support.npz')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    options=parser.add_mutually_exclusive_group()
    options.add_argument('--scoped',action='store_true')
    options.add_argument('--separate',action='store_true')
    args=parser.parse_args()
    archive=build(args.scoped,args.separate)
    if args.output.exists() and args.output.read_bytes()!=archive:
        parser.error('Choose another path to avoid overwriting an existing file')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_bytes(archive)
    print(hashlib.sha256(archive).hexdigest(),args.output)
