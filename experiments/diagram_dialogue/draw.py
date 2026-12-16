"""Interactive prototype. Open the SVG separately and refresh after edits."""
import argparse
from pathlib import Path
from wirevm.tools.drawing_session import Session


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path,help='new SVG file for this session')
    parser.add_argument('nodes',nargs='*',help='initial Name=colour pairs')
    parser.add_argument('--trace',action='store_true')
    args=parser.parse_args()
    session=Session([pair.split('=',1) for pair in args.nodes])
    with args.output.open('x') as stream:
        stream.write(session.svg)
    print('SVG',args.output.resolve(),'· English, one edit at a time. Ctrl-D to exit.')
    while True:
        try:
            text=input('You › ').strip()
        except EOFError:
            break
        if not text:
            continue
        trace=session.submit(text)
        if args.trace:
            for choice,result in trace:
                print(' ',choice.key,'·',result.status,result.error)
        print('Assistant ›',trace[-1][1].message)
        args.output.write_text(session.svg)


if __name__=='__main__':
    main()
