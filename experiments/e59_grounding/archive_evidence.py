"""Keep source positions for the candidate forms separate from policy training labels."""
from pathlib import Path
import csv

from experiments.e37_planning.export import publish

WORK = Path('../external-data/wirevm/e59')

if __name__ == '__main__':
    with (WORK / 'evidence.csv').open() as data:
        header, *records = csv.reader(data)
    print(publish('toolVSS/detail-evidence-v1', header, records))
