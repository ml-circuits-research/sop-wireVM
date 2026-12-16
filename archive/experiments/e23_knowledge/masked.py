"""Compare social conversation after knowledge training using the established E17 review."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e20_generalize'))
import review
review.root=root
review.groups={1:['brief','fast64-24','fast64-48'],2:['brief','fast64-48','pairs64-24','pairs64-48']}
review.groups[3]=['brief','pairs64-48','switch64-24','switch64-48']
review.groups[4]=['brief','pairs64-48','switch64-48','continue64-8']
if __name__=='__main__':review.main()
