"""Run the frozen E82 named-field VSA projection on exactly the scored test dialogues."""
import json
from observed import PATH, test_rows
from observations import load
from train import infer
from wirevm.reading import Readings
from wirevm.tools import destinations as g
from wirevm.tools.dialogue import assertion


def main():
    data = load('test')
    data['rows'] = test_rows()
    reader = Readings('rvss')
    y, _ = infer('bound', data, reader.known)
    goals, values = [], set()
    for r, flags in zip(data['rows'], y, strict=True):
        o = r['obs']
        fields = data['schema'][o['service']]
        selected = [k for k, flag in zip(fields, flags) if flag]
        goals.append(selected)
        matches = g.compatible(o['rows'], o['visible'], fields)
        values.update(assertion(v) for v in g.resolve(matches, selected).values())
    (PATH/'reference.json').write_text(json.dumps(goals))
    print('questions', len(goals), 'possible surfaces', len(values), flush=True)
    reader.read(sorted(values), jobs=12, chunk=110)


if __name__ == '__main__':
    main()
