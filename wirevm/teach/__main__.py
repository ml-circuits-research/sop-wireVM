"""Check contracts for new wires. Training runs use the domain's execution environment."""
import argparse
import json
import sys

from .contracts import inspect_contract


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['arithmetic']:
        from .arithmetic import main as arithmetic
        return arithmetic(argv[1:])
    ap = argparse.ArgumentParser(prog='python3 -m wirevm.teach', description=__doc__)
    sub = ap.add_subparsers(dest='command', required=True)
    c = sub.add_parser('contract', help='inspect type declarations and registered actions')
    c.add_argument('paths', nargs='+', help='schema files with the relevant declarations')
    c.add_argument('--plugin', action='append', default=[], help='provider module to load')
    c.add_argument('--type', action='append', default=[], dest='names', help='select a type')
    sub.add_parser('arithmetic', help='teaching pipeline for binary arithmetic only')
    args = ap.parse_args(argv)
    try:
        print(json.dumps(inspect_contract(args.paths, args.plugin, args.names), indent=2))
    except (OSError, ImportError, ValueError, TypeError) as e:
        ap.error(str(e))
    return 0


if __name__ == '__main__':
    sys.exit(main())
