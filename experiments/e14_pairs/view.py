import sys,json,csv
from pathlib import Path
root=Path(__file__).parent
file=sys.argv[1]
panel=(root.parent/'e13_dialogue' if file=='short' else root)
cases=list(csv.DictReader(open(panel/'cases.csv')))
runs=[json.loads((root/(x+'.json')).read_text()) for x in sys.argv[2:]]
for i,(q,*results) in enumerate(zip(cases,*runs,strict=True),1):
    print(i,q['user'],'|',' | '.join(r['text'] for r in results))
