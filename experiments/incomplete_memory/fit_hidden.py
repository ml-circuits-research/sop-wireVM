"""Six speech passes interleaved with six full passes under the original budget."""
import argparse

from prepare_hidden import HERE, OUT, PLAN, ORIGINAL, load
from learn_state import train


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--reproduce',action='store_true')
    if parser.parse_args().reproduce:
        path = OUT/'control'
        path.mkdir(exist_ok=True)
        train(out=path,here=path)
        assert load(path/'fit.json')['sha256']==load(ORIGINAL/'fit.json')['sha256']
    else:
        train(alternate=True,out=OUT,here=HERE,protocol=PLAN)
