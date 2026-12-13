"""Perception: a loader that adds a vm.num wire for every number a nominal of the circuit states.

`@q1 vm.num value=48 of=$w3 unit="clips"`. The machine runs it on every circuit it loads (register_loader);
the model does not choose it. It reads the nominals soplang-nlu wrote; it does not analyse text.
"""
import re

from ..sop import ATOM, REF, STR, Wire
from ..twires import register_kind, register_loader
from ..vm import fmt

NUMBER = re.compile(r'^\$?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)%?$')
ORDINAL = re.compile(r'^(\d+)(?:st|nd|rd|th)$', re.I)
CLOCK = re.compile(r'^(\d{1,2}):(\d{2})$')
WITH_UNIT = re.compile(r'^(\d+(?:\.\d+)?)([A-Za-z]+)$')



def number_of(word):
    m = NUMBER.match(word)
    return float(m.group(1).replace(',', '')) if m else None


def quantities(words):
    """The numbers among the words of one nominal, in order: [(value, form, unit)]. soplang-nlu's words are
    the text's own: "20,000" arrives as "20" and "000", "22kg" and "3rd" and "10:45" as one word each.
      20 000     -> 20000          (a word of three digits after a number of one to three digits)
      22kg       -> 22, unit "kg"
      3rd        -> 3, form ordinal
      10:45      -> 10.75, form time (hours)
    """
    out, i = [], 0
    while i < len(words):
        word = words[i]
        value = number_of(word)
        if value is not None:
            if re.fullmatch(r'\d{1,3}', word):
                while i + 1 < len(words) and re.fullmatch(r'\d{3}', words[i + 1]):
                    i += 1
                    value = value * 1000 + float(words[i])
            out.append((value, None, None))
        elif ORDINAL.match(word):
            out.append((float(ORDINAL.match(word).group(1)), 'ordinal', None))
        elif CLOCK.match(word):
            h, m = CLOCK.match(word).groups()
            out.append((float(h) + float(m) / 60.0, 'time', None))
        elif WITH_UNIT.match(word):
            v, unit = WITH_UNIT.match(word).groups()
            out.append((float(v), None, unit))
        i += 1
    return out


def numbers_of_nominals(vm, wires):
    for w in wires:
        if w.type != 'syntax.nominal':
            continue
        head = w.get('head', '')
        head_unit = head if not quantities([head]) else None
        for value, form, unit in quantities([word for _, word in w.strings()]):
            slots = [('value', ATOM, fmt(value)), ('of', REF, w.id)]
            if unit or head_unit:
                slots.append(('unit', STR, unit or head_unit))
            if form:
                slots.append(('form', ATOM, form))
            vm.into_wmem(Wire(vm.new_id('q'), 'vm.num', slots), 'problem')


# The wires soplang-nlu writes: a nominal can be a parameter (accepts=nominal); none of them is a fact.
register_kind('nominal', lambda vm, ref: vm.wmem[ref].type == 'syntax.nominal', not_a_fact=('syntax.',))
register_loader(numbers_of_nominals)
