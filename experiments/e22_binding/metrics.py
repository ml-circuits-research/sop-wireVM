from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e20_generalize'))
import measure
measure.root=root
if __name__=='__main__':measure.run(['brief','ordinary1','binding1','ordinary3','binding3','half','threequarters'])
