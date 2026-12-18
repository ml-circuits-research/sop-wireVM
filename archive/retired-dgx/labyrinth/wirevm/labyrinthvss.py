"""Session adapter for wirevm.converse. Planning lives in wirevm.tools.labyrinth."""
from . import parse, reading
from .tools.labyrinth import Policy, project


def _wire_count(circuits):
    """Guard the transport boundary. The reader remains responsible for validateSyntax."""
    if not isinstance(circuits, (list, tuple)) or not circuits:
        raise ValueError('expected a nonempty sequence of sentence circuits')
    count = 0
    for sop in circuits:
        if not isinstance(sop, str):
            raise ValueError('missing sentence reading')
        wires = parse(sop)
        ids = {w.id for w in wires}
        if not any(w.strings() for w in wires) or len(ids) != len(wires) or any(
            not w.type.startswith('syntax.') or any(target not in ids for _, target in w.refs())
            or any(not isinstance(v, str) for _, v in w.strings()) for w in wires
        ):
            raise ValueError('expected a closed sentence reading with unique wire IDs')
        count += len(wires)
    return count


class LabyrinthChat:
    strategy = 'labyrinthVSS'

    def __init__(self, folder=None, reader=None):
        if folder is None:
            raise ValueError('supply a labyrinthVSS checkpoint')
        self.policy = Policy.load(folder)
        self.reader = reader if reader is not None else reading.Readings('spacy-direct')
        self.explain = False
        self.reset()

    def reset(self):
        self.task = None
        self.history = []
        self._clear_trace()

    def attach_task(self, *, fields, goals, options, navigator):
        """Opt-in only. The trusted caller supplies goals and the two visible row names."""
        from .tools.labyrinth.task import Task
        if self.task is not None:
            raise ValueError('task already pending')
        self.task = Task.create(fields,goals,options,navigator)

    def _clear_trace(self):
        self.calls = []
        self.evidence = []
        self.explanation = {}

    def _abstain(self, reason):
        self.explanation['session_status'] = reason
        return dict(text='', circuits=[], sentences=[], status='abstained', wires=0, drift=0)

    def respond(self, user, limit=72, sentences=4):
        """Record the real speaker, then commit only a completely re-read response."""
        if user.get('role', 'user') != 'user':
            raise ValueError('only user turns can be submitted')
        if not isinstance(limit, int) or not isinstance(sentences, int) or min(limit, sentences) < 0:
            raise ValueError('expected nonnegative call and sentence budgets')
        _wire_count(user.get('circuits'))
        turn = project(dict(user, role='user'))
        self._clear_trace()
        self.history.append(turn)
        if not limit or not sentences:
            return self._abstain('empty-budget')

        next_task = None
        if self.task is None:
            result = self.policy.plan(list(self.history), limit=limit, sentences=sentences)
        else:
            result,next_task = self.task.advance(turn,limit)
        self.calls = [call for sop in result['calls'] for call in parse(sop)]
        self.explanation = dict(result['explanation'])
        self.explanation.pop('reachable_texts', None)  # offline coverage only
        if self.explain:
            self.explanation['executed'] = [str(call) for call in self.calls]
        if result['status'] != 'complete':
            return self._abstain('policy-abstained')
        if not self.calls:
            return self._abstain('missing-trace')
        outputs = result['sentences']
        if not isinstance(outputs, (list, tuple)) or not outputs or any(
                not isinstance(s, str) or not s.strip() for s in outputs):
            return self._abstain('empty-output')
        if len(self.calls) > limit or len(outputs) > sentences:
            return self._abstain('over-budget')

        try:
            circuits = self.reader.read(outputs)
        except reading.ReaderUnavailable:
            return self._abstain('output-reader-unavailable')
        if len(circuits) != len(outputs):
            return self._abstain('incomplete-output')
        try:
            count = _wire_count(circuits)
        except ValueError:
            return self._abstain('unreadable-output')

        reply = project(dict(role='assistant', texts=outputs, circuits=circuits))
        self.history.append(reply)
        self.task = next_task
        self.evidence = result['evidence']
        self.explanation['session_status'] = 'complete'
        return dict(text=' '.join(outputs), circuits=circuits, sentences=outputs,
                    status='complete', wires=count, drift=0)
