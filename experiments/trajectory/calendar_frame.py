"""Change representations of witnessed date and clock values, keeping the selector fixed."""
from collections import Counter
from datetime import date, time, timedelta
import json

from binder import aliases, fit, freeze
from prefixes import HERE, SPLITS, source, sha
from wirevm.tools.discourse import fields, surface
from wirevm.tools.value_frames import Codec, units, spans


def framed(counts, schema):
    types, year = units(counts)
    assert year is not None
    return Codec(types, fields(schema), year)


def shifted(counts, schema):
    codec = framed(counts, schema)
    codec.year += 1
    return codec


def verify_units(year):
    """Independent format round trip, without the reader or learned selection."""
    checklist = Counter()
    day = date(year, 1, 1)
    while day.year == year:
        words = surface(day.strftime('%B')+' '+str(day.day))
        assert list(spans(words, year)) == [((0, 2), 'day', day.isoformat())]
        assert not list(spans(words, None))
        checklist['no_calendar'] += 1
        try:
            moved = day.replace(year=year+1)
        except ValueError:
            assert not list(spans(words, year+1))
        else:
            assert list(spans(words, year+1)) == [((0, 2), 'day', moved.isoformat())]
            checklist['shifted_year'] += 1
        day += timedelta(days=1)
    for i in range(24*60):
        clock = time(i//60, i%60)
        words = surface(clock.strftime('%I:%M %p').lstrip('0'))
        expected = [((0, 3), 'minute', clock.isoformat('minutes'))]
        for yr in (year, None, year+1):
            assert list(spans(words, yr)) == expected
        checklist['minute'] += 1
    return dict(checklist)


def verify():
    maps = aliases(source('train')[1])
    audit = []
    for observed in (*maps, maps[0]+maps[1]):
        types, year = units(observed)
        audit.append(dict(year=year, keys=dict(Counter(types.values()))))
    assert all(entry['year'] == year for entry in audit)
    return dict(folds_and_union=audit, format_check=verify_units(year),
                protocol=sha((HERE/'frames.md').read_bytes()))


if __name__ == '__main__':
    import sys
    info = verify()
    print(info, flush=True)
    if '--fit' in sys.argv:
        fit(framed)
        for f in (framed, shifted):
            info[f.__name__] = {s: freeze(s, f) for s in SPLITS[1:]}
        (HERE/'frame-bindings.json').write_text(json.dumps(info, indent=2)+'\n')
