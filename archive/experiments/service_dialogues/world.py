"""Build and validate one local service and select goals independently of policies."""
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import json
import os

from prefixes import files
from wirevm.tools.offer_table import Table, digest

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['PILOT_DATA'])
SERVICE = 'Flights_4'
ORIGIN, DESTINATION, OUT, BACK = FIELDS = (
    'origin_airport', 'destination_airport', 'departure_date', 'return_date')


def archive():
    records = []
    for _, name, batch in files(('test',)):
        if name == 'schema.json':
            service = next(x for x in batch if x['service_name'] == SERVICE)
            continue
        for d in batch:
            for i, t in enumerate(d['turns']):
                for f in t['frames']:
                    c = f.get('service_call')
                    if f['service'] == SERVICE and c:
                        ref = f"{d['dialogue_id']}@{i}"
                        records.append(((SERVICE, c['method']), ref, c['parameters'], f['service_results']))
    return service, records


def build():
    service, records = archive()
    world = Table(service, ((name, source, rows) for name, source, _, rows in records))
    counts, pool, bad = defaultdict(Counter), defaultdict(dict), set()
    audit = []
    for name, source, args, rows in records:
        expected = {digest((name, row)) for row in rows}
        read = world.read(name, args)
        actual = set(read.rows) if read else set()
        ok = bool(read) and actual == expected
        method = name[1]
        totals = counts[method]
        totals.update(calls=1, exact=int(ok), empty=int(not rows), missed=len(expected-actual),
                      extra=len(actual-expected))
        audit.append((source, method, len(expected), len(actual), len(expected-actual), len(actual-expected)))
        spec = world.spec[name]
        req = {k:args[k] for k in spec['required_slots']}
        uid = digest((name, req))
        if spec['optional_slots'] | args != spec['optional_slots'] | req:
            continue
        if not ok or not rows:
            bad.add(uid)
            continue
        if req[ORIGIN] == req[DESTINATION] or any(date.fromisoformat(req[k]).year != 2019
                                                 for k in (OUT, BACK) if k in req):
            continue
        if BACK in req and req[BACK] <= req[OUT]:
            continue
        pool[method].setdefault(uid, (uid, source, name, req))
    goals = []
    for method in sorted(pool):
        keys = sorted(pool[method].keys() - bad)
        counts[method].update(eligible=len(keys), rows=len(world.rows[(SERVICE, method)]))
        for i, key in enumerate(keys[:48]):
            uid, source, name, required = pool[method][key]
            fields = tuple(required)
            hidden = tuple(fields[(i//2+j) % len(fields)] for j in range(1+i%2))
            goals.append((uid, source, name, required, hidden))
    return world, goals, counts, audit


if __name__ == '__main__':
    _, goals, counts, _ = build()
    print(json.dumps(counts), len(goals), digest(goals))
