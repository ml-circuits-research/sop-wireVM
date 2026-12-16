"""Diagnostic only. Can a fixed offset and a weekday agree under every reference?"""
import argparse
from calendar import day_name
from datetime import date, timedelta
import json
from pathlib import Path
from unittest.mock import patch

from wirevm.tools.entry_evidence import WORD, dates

HERE = Path(__file__).resolve().parent


def observed(word, origin, terms):
    with patch.dict(WORD, terms):
        return [v for _, _, v in dates((word,), origin)]


def compare(report):
    # Use the calendar convention of the interpreter, including the current day.
    days = {name.casefold(): i for i, name in enumerate(day_name)}
    default = dict(WORD)
    learned = report['profiles']['learned']['terms']
    anchor = date.fromisoformat(report['clock'])
    records = []
    for name in ('before', 'reference', 'next'):
        for word in sorted(days.keys() & set(learned[name])):
            offset, a, b, n, m = report['counts']['day'][word]
            case = dict(token=word, offset=offset, training_support=a+b, training_total=n+m, clocks=[])
            for shift in range(8):
                clock = anchor + timedelta(days=shift)
                weekday = clock + timedelta(days=(days[word]-clock.weekday()) % 7)
                predicted = observed(word, clock, learned)
                original = observed(word, clock, default)
                case['clocks'].append(dict(origin=clock.isoformat(), weekday=weekday.isoformat(),
                                           original=original, learned=predicted,
                                           matches=predicted == [weekday.isoformat()]))
            records.append(case)
    return records


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    rows = compare(json.loads((HERE/'learned.json').read_text()))
    path = HERE/'clock_aliases.json'
    if parser.parse_args().verify:
        assert rows == json.loads(path.read_text())
    else:
        path.write_text(json.dumps(rows, indent=2)+'\n')
    for row in rows:
        print(row['token'], row['training_support'], row['training_total'],
              [c['matches'] for c in row['clocks']])
