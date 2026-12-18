"""Generate a multi-sentence reply from a session of SOP readings and previously decoded circuits."""
import argparse
from pathlib import Path
import numpy as np
import torch

from . import assistant, decode_nl, distribution, reading, textdata
from .assistant import CONTEXT, START, END, SENT, TURN, DEVICE, MAX_COPY
from .compose import Compose, materialize
from .point import PointVSA, load_predictor
from .recent import RecentWire
from .decode_vsa import Prefix
from .sop import STR, REF, ATOM


def read_turns(messages, *, reader=None):
    rows = [textdata.sentences(m) for m in messages]
    circuits = iter((reader or reading).read([s for row in rows for s in row]))
    return [dict(role='user', texts=row, circuits=[next(circuits) for _ in row]) for row in rows]


class Chat:
    def __init__(self, folder, *, recent=None):
        with distribution.directory(folder) as root:
            self.codec, self.net, self.epoch = load_predictor(root)
            self.realize = decode_nl.load(root/'decodeNL.zip')
            if (root/'anchors.npz').is_file():
                from . import anchors
                anchors.load(self.codec, root/'anchors.npz')
        if isinstance(self.net, PointVSA):
            self.decoder = RecentWire(self.codec.enc, self.net, self.codec.vocab, max_wires=48, policy=recent)
        else:
            if recent is not None:
                raise ValueError('recent policy requires a pointVSA predictor')
            self.decoder = Compose(self.codec.enc, self.net, self.codec.vocab, max_wires=48)
        self.lexical = [s for s in self.codec.symbols if s[0] == STR]
        self.trace_scores = None
        self.reset()

    def reset(self):
        self.points = []
        self.sources = []
        self.decoder.context(())
        if self.codec.meaning:
            self.codec.meaning.cache.clear()

    def append(self, point, source=()):
        self.points.append(point)
        self.sources.append(source)
        if len(self.points)>CONTEXT:
            self.points.pop(0)
            self.sources.pop(0)

    def predict(self, prefix, complete):
        """Predict the type, keys and values of one point, constrained only by the declared schema."""
        net, codec = self.net, self.codec
        x = torch.as_tensor(np.asarray(self.points), device=DEVICE)
        if isinstance(net, PointVSA):
            vector = net(x[None])[0].cpu().numpy()
            if not prefix.pending:
                if prefix.types and self.decoder.stopped(vector, prefix):
                    return SENT
                if not prefix.types and complete:
                    score = vector @ codec.enc.atom('end:turn')
                    if score > max(vector @ t for t in self.decoder.types.values()):
                        return TURN
            return vector, None
        h = net.encode(x[None])[0]
        state = net.state(h[-1])[None,None]
        prev = START
        ids = codec.ids
        def next_symbol(options, lexical=False):
            nonlocal state, prev
            y, state = net.fields(codec.book[ids[prev]][None,None], state)
            logits = net.scores(y[0,0], codec.book).cpu().numpy()
            options = [s for s in options if s in ids]
            if lexical and self.lexical:
                start = ids[self.lexical[0]]
                options.append(codec.symbols[start+int(logits[start:].argmax())])
            if not options:
                raise ValueError('no legal field')
            prev = max(options, key=lambda op:logits[ids[op]])
            if self.trace_scores is not None:
                self.trace_scores.append(float(logits[ids[prev]] - np.logaddexp.reduce(logits.astype('d'))))
            if prev[0]=='copy':
                weights = (net.source(h) @ net.copy(y[0,0])).cpu().numpy()
                j = prev[1]
                src = max((i for i,s in enumerate(self.sources) if j<len(s)), key=weights.__getitem__)
                if self.trace_scores is not None:
                    p = weights.astype('d') / np.sqrt(96)
                    self.trace_scores.append(float(p[src] - np.logaddexp.reduce(p)))
                return STR, self.sources[src][j]
            return prev

        pos = len(prefix.types)
        schema = codec.enc.contract
        choices = [('type', t) for t in sorted(prefix.pending.get(pos, schema.slots))] if pos<prefix.limit else []
        if pos and not prefix.pending:
            choices.append(SENT)
        if not pos and complete:
            choices.append(TURN)
        op = next_symbol(choices)
        if op in [SENT, TURN]:
            return op
        name = op[1]
        required = schema.required[name].copy()
        specs = schema.slots[name]
        slots = []
        for i in range(self.decoder.max_slots+1):
            options = [] if required else [END]
            if i < self.decoder.max_slots:
                options.extend(('key', name, k) for k,spec in specs.items()
                               if spec['many'] or not any(t[0] == k for t in slots))
            op = next_symbol(options)
            if op == END:
                break
            key = op[2]
            required.discard(key)
            spec = specs[key]
            choices = [(ATOM, a) for a in spec['options']]
            if 'ref' in spec['kinds']:
                for dest in range(prefix.limit):
                    if dest == pos:
                        continue
                    test = slots + [(key, REF, dest-pos)]
                    if schema.advance(name, test, prefix.types, prefix.pending) is not None:
                        choices.append((REF,dest-pos))
            if 'string' in spec['kinds']:
                choices.extend(('copy', j) for j in range(max(map(len, self.sources))))
            kind, val = next_symbol(choices, 'string' in spec['kinds'])
            slots.append((key, kind, val))
        # The factor head produces a composed point. Decode that point with the independent unbinder.
        proposal = prefix.candidate(name, slots)
        if proposal is None:
            raise ValueError('ineligible reference')
        return proposal[0], (name, tuple(slots))

    @torch.inference_mode()
    def respond(self, user, limit=72, sentences=4):
        if not user['circuits'] or not all(user['circuits']):
            raise ValueError('input has no complete reading')
        for p, source, _ in self.codec.rows([user]):
            self.append(p,source)
        self.append(self.codec.control('role:assistant'))
        self.decoder.context(v for source in self.sources for v in source)
        replies, circuits, current = [], [], []
        prefix = Prefix(self.codec.enc, self.decoder.limit)
        status = 'limit'
        drift = wires = 0
        saved = (self.points[:],self.sources[:])
        for _ in range(limit):
            try:
                point = self.predict(prefix, bool(circuits))
            except ValueError as exc:
                status = str(exc)
                break
            if len(point)==1:
                if point == TURN:
                    status = 'complete'
                    break
                sop = materialize(current)
                text = self.realize.decode(sop)[0]
                if not text:
                    status = 'empty'
                    break
                replies.append(text)
                circuits.append(sop)
                current = []
                self.append(self.codec.control('end:sentence'))
                saved = (self.points[:],self.sources[:])
                if len(circuits) == sentences:
                    status = 'sentence-limit'
                    break
                prefix = Prefix(self.codec.enc, self.decoder.limit)
                continue
            point, factors = point
            hit = self.decoder.wire(point, prefix)
            if hit is None:
                status = 'decode'
                break
            entry, proposal = hit
            wires += 1
            drift += factors is not None and entry != factors
            current.append(entry)
            prefix.append(*entry, proposal)
            self.append(self.codec.point(proposal[0], [v for k,kind,v in entry[1] if kind==STR]))
        self.points, self.sources = saved
        self.append(self.codec.control('end:turn'))
        return dict(text=' '.join(replies), circuits=circuits, sentences=replies, status=status, wires=wires, drift=drift)


def open_chat(folder=None, *, strategy=None):
    """Shared local conversation entry point. Existing callers may still use Chat directly."""
    if strategy=='labyrinthVSS':
        from .labyrinthvss import LabyrinthChat
        return LabyrinthChat(folder)
    if strategy=='toolVSS':
        from .toolvss import ToolChat
        return ToolChat(folder)
    if strategy not in (None,'wireVSS','pointVSA'):
        raise ValueError(f'unknown dialogue strategy {strategy}')
    if folder is None:
        raise ValueError('supply the Python chat bundle for this strategy')
    result=Chat(folder)
    if strategy and isinstance(result.net,PointVSA)!=(strategy=='pointVSA'):
        raise ValueError('model and requested strategy differ')
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--models',type=Path)
    ap.add_argument('--strategy',choices=['wireVSS','pointVSA','toolVSS','labyrinthVSS'])
    ap.add_argument('--ask', action='append')
    ap.add_argument('--explain', action='store_true',help='Print toolVSS or labyrinthVSS diagnostics to stderr.')
    args = ap.parse_args()
    if not args.models and args.strategy=='labyrinthVSS':
        ap.error('--strategy labyrinthVSS requires --models PATH')
    if not args.models and args.strategy!='toolVSS':
        ap.error('supply --models with a Python bundle or --strategy toolVSS')
    bot = open_chat(args.models,strategy=args.strategy)
    reader=bot.reader if args.strategy in ('toolVSS','labyrinthVSS') else None
    if args.explain:
        if reader is None:
            ap.error('--explain requires --strategy toolVSS or labyrinthVSS')
        bot.explain=True
    def respond(turn):
        reply=bot.respond(turn)
        if args.explain:
            import json,sys
            print(json.dumps(bot.explanation,ensure_ascii=False),file=sys.stderr)
        print(reply['text'] or '['+reply['status']+']')
    if args.ask:
        for turn in read_turns(args.ask,reader=reader):
            respond(turn)
    else:
        while True:
            try:
                prompt = input('> ').strip()
            except EOFError:
                break
            if prompt == '/reset':
                bot.reset()
            elif prompt:
                respond(read_turns([prompt],reader=reader)[0])


if __name__ == '__main__':
    main()
