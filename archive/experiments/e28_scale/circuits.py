"""Reuse the E19 whole-reply cache for one additional full pass versus the E19 baseline."""
import sys,argparse
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'e19_circuits'))
import train
if __name__=='__main__':
    assert train.DEVICE=='cuda'
    train.root=train.work.parent/'e28'
    train.run(argparse.Namespace(name='e28-double',seed=37,dim=8192,width=512,layers=6,context=128,
              dropout=.1,batch=128,lr=.0004,warmup=300,epochs=2,modules=153,staged=0,loss='cosine'))
