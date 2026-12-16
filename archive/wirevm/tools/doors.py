"""Doors: reach an earlier turn from the request itself, or stop at the request.

Every turn of the session is in working memory as the reader wrote it, under its dialog.turn. A run has two kinds
of call:

  tool.refer mention=$a to=$b   a tie from a nominal of the current turn to a nominal of an earlier turn: two
                                mentions of one thing. The contract is the proposed one
                                (schemas/proposed/meaning.sop): both parameters are nominals, and the call writes a
                                meaning.same wire. Which pair is the model's choice.
  tool.halt answer=$w           on a clause that holds a tied nominal: the earlier statement the tie reaches is the
                                answer, so the answer rests on the request through the tie. Or, at any time, on an
                                interrogative clause of the current turn: the dead end ("nothing here answers this").

Nothing in this module reads a word of the text. Experimental: experiments/doors/README.md.
"""
from pathlib import Path

from .. import schema
from ..sop import REF, Wire, parse
from ..twires import register
from ..vm import VM
from . import dialogue

PROPOSED = Path(__file__).resolve().parents[2] / 'schemas/proposed/meaning.sop'
# Only the contract of tool.refer is taken from the proposed file: its other TWires are not built.
schema.add_text('\n'.join(str(w) for w in parse(PROPOSED.read_text())
                          if w.type == 'tool.param' and w.get('twire') == 'tool.refer'))
NAMES = ['tool.halt', 'tool.refer']


def refer(vm, call):
    tie = Wire(vm.new_id('d'), 'meaning.same', [('mention', REF, call.get('mention')), ('to', REF, call.get('to')),
                                                ('by', REF, call.id)])
    vm.into_wmem(tie, call.id)
    return [tie.id]


register('tool.refer', None, refer, tier=3)


class DoorVM(VM):
    """`current` holds the ids of the wires of the turn being answered."""
    current = frozenset()

    def fork(self):
        new = super().fork()
        new.current = self.current
        return new

    def ties(self):
        return [w for w in self.wmem.values() if w.type == 'meaning.same']

    def reached(self):
        """The clauses of earlier turns that hold a tied nominal: the statements a tie leads to."""
        tied = {t.get('to') for t in self.ties()}
        return [w.id for w in self.wmem.values()
                if w.type == 'syntax.clause' and w.id not in self.current and tied & {v for _, v in w.refs()}]

    def said(self, clause):
        """What a reached statement says of the tied thing: its other nominals."""
        tied = {t.get('to') for t in self.ties()}
        return [v for _, v in self.wmem[clause].refs() if v not in tied and self.wmem[v].type == 'syntax.nominal']

    def check(self, call):
        reason = super().check(call)
        if reason:
            return reason
        if call.type == 'tool.refer':
            if self.ties():
                return 'one tie in a run'
            if call.get('mention') not in self.current or call.get('to') in self.current:
                return 'a tie goes from the current turn to an earlier one'
        if call.type == 'tool.halt':
            answer = self.wmem[call.get('answer')]
            if answer.type != 'syntax.clause':
                return 'a run ends on a clause'
            if answer.id in self.current:
                return None if answer.get('form') == 'interrogative' else 'the dead end is the question itself'
            if answer.id not in self.reached():
                return 'no tie reaches this statement'
        return None

    def outcome(self):
        """('source', clause id) when the run ended on a reached statement, ('open', clause id) at the dead end,
        ('none', None) when it did not end."""
        if not self.halted:
            return 'none', None
        return ('open' if self.answer_wire in self.current else 'source'), self.answer_wire


def machine(earlier, request, speakers=None, vm=DoorVM):
    """A machine holding the earlier turns and the request, each a circuit read by soplang-nlu. Returns the
    machine and the ids of each turn's wires, the request last. speakers: one of 'user', 'assistant' per turn."""
    turns = list(earlier) + [request]
    speakers = speakers or ['user'] * len(turns)
    m, ids = vm(), []
    for index, (sop, speaker) in enumerate(zip(turns, speakers, strict=True)):
        last = index == len(turns) - 1
        made = dialogue.turn(sop, index, speaker)
        for w in made:
            m.into_wmem(w, 'problem' if last else 'history')
        ids.append([w.id for w in made])
    m.current = frozenset(ids[-1])
    return m, ids
