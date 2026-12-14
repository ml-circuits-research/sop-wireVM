"""Evaluate on the same conversation histories with names and order masked."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e20_generalize'))
import review
review.root=root
review.groups={1:['brief','scene1','scene2'],2:['brief','half','threequarters'],3:['brief','scene4','scene8']}
if __name__=='__main__':review.main()
