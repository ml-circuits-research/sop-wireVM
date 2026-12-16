"""Use the public, hash-checked counts and the reader and renderer of the frozen dialogue archive."""
import csv
import json
from bootstrap import published
from build_table import ROOT
from wirevm.tools.expectations import Expectations


def table():
    checks = json.loads((ROOT/'table.json').read_text())['dataset_manifests']
    return Expectations(*(published('toolVSS/expect-'+k+'-v1', checks[k]) for k in ('expectations','replies')))


def forms():
    with (ROOT/'forms.csv').open() as f:
        return list(csv.DictReader(f))
