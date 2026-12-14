"""Evaluate both action policies against the deployed wireVSS on identical histories."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e20_generalize'))
import review
review.root=root
review.groups={i:['brief','ordinary'+str(n),'binding'+str(n)] for i,n in enumerate((1,3),1)}
review.groups[3]=['brief','binding3','half','threequarters']
if __name__=='__main__':review.main()
