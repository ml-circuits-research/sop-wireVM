"""Use the prior blinded development rubric, without transferring nonidentical histories."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e20_generalize'))
import review

review.root=root
review.groups={1:['brief','permuted-800','real-800'],2:['brief','permuted','real']}
if __name__=='__main__':review.main()
