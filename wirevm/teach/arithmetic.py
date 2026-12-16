"""python3 -m wirevm.teach arithmetic <command>: the steps of teaching a TWire (wirevm/teach/pipeline.py).

    python3 -m wirevm.teach arithmetic run schemas/teach/rem.sop --report runs/teach/rem.json

A failing gate prints what failed and what to look at, and exits with status 1.
"""
import argparse
import json
import os
import sys

from . import bench, data as D, pipeline as P, spec as S

DEFAULT_WORK = 'runs/teach'


def work_of(args):
    if args.work:
        return args.work
    name = os.path.splitext(os.path.basename(args.spec))[0] if getattr(args, 'spec', None) else 'default'
    return os.path.join(DEFAULT_WORK, name)


def show(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -m wirevm.teach arithmetic', description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)

    def command(name, help_, spec=False):
        c = sub.add_parser(name, help=help_)
        if spec:
            c.add_argument('spec', help='the teaching spec, e.g. schemas/teach/rem.sop')
        c.add_argument('--work', help=f'work directory (default {DEFAULT_WORK}/<spec name>)')
        return c

    c = command('generate', 'problems and twins from the spec', spec=True)
    c.add_argument('--seed', type=int, default=1)
    for split, n in P.COUNTS.items():
        c.add_argument(f'--{split.replace("_", "-")}', type=int, default=n, dest=split)
    command('discover', 'verified traces for the generated problems')
    command('check', 'the data-quality gates')
    c = command('base', 'train and save the existing model (M0 on the micro-world)')
    c.add_argument('--seed', type=int, default=1)
    c = command('finetune', 'continue training the existing model on the new examples')
    c.add_argument('--n', type=int, help='use only the first n kept training problems')
    c.add_argument('--replay', type=float, default=1.0, help='old problems per new one (0: none)')
    c.add_argument('--no-contrast', action='store_true', help='leave the contrast problems out')
    command('evaluate', 'closed loop on held-out problems, before and after; the evaluation gates')
    c = command('curve', 'solved share against the number of new examples, two seeds, with ablations', spec=True)
    c.add_argument('--seeds', type=int, nargs='+', default=[1, 2])
    c.add_argument('--sizes', type=int, nargs='+', default=list(P.SIZES))
    c = command('show', 'held-out problems the fine-tuned model gets wrong')
    c.add_argument('--split', default='test_wording', choices=S.SPLITS[1:])
    c = command('bench-add', 'append verified held-out examples to benchmarks/teach/')
    c.add_argument('--per-split', type=int, default=8)
    command('bench-check', 'replay every example of the benchmark')
    c = command('run', 'every step; writes one JSON report', spec=True)
    c.add_argument('--seed', type=int, default=1)
    c.add_argument('--report', help='where to write the report (JSON)')
    c.add_argument('--curve-seeds', type=int, nargs='*', default=[1, 2])
    c.add_argument('--sizes', type=int, nargs='+', default=list(P.SIZES))
    c.add_argument('--no-bench', action='store_true', help='do not add examples to the benchmark')
    args = ap.parse_args(argv)
    work = work_of(args)
    try:
        if args.command == 'generate':
            show(P.generate(args.spec, work, args.seed, {s: getattr(args, s) for s in P.COUNTS}))
        elif args.command == 'discover':
            show(P.discover(work))
        elif args.command == 'check':
            gates, info = P.check(work)
            show({'gates': gates, 'info': info})
        elif args.command == 'base':
            print(P.base(work, args.seed))
        elif args.command == 'finetune':
            show(P.finetune(work, args.n, args.replay, not args.no_contrast))
        elif args.command == 'evaluate':
            show(P.evaluate(work))
        elif args.command == 'curve':
            P.curve(args.spec, work, args.seeds, args.sizes)
        elif args.command == 'show':
            show(P.failures(work, args.split))
        elif args.command == 'bench-add':
            show(P.bench_add(work, args.per_split))
        elif args.command == 'bench-check':
            n, failures = bench.verify()
            print(f'{n} examples replayed, {len(failures)} failures')
            for f in failures:
                print(f)
            return 1 if failures else 0
        elif args.command == 'run':
            report = P.run(args.spec, work, args.seed, args.report, curve_seeds=args.curve_seeds, sizes=args.sizes,
                           add_to_bench=not args.no_bench)
            return 0 if report['result'] == 'passed' else 1
    except (D.GateFailed, S.SpecError, bench.Refused) as e:
        print(f'STOPPED: {e}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
