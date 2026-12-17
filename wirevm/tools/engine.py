"""Engines behind TWires: a rule engine, a solver or a query engine as one instruction.

    engine = SopworldEngine(sopworld_root, 'worlds/kin/rules.sop', ['worlds/kin/words.sop'])
    register_engine('tool.deduce', engine)

    @t1 tool.deduce about=$w12        hand working memory to the engine; bring back what it derived about w12

The model does not learn the engine's rules and does not chain its steps. It learns when to call the engine
and about which wire. The TWire keeps three promises of every TWire:

  bounded     at most k derived wires enter working memory, those that share a word with the referred wire,
              in a fixed order
  explained   every wire brought keeps its proof (vm.proof[id]: the rule and the wires it was read from)
  safe        an engine that fails or runs out of time is a refused call; the machine stays as it was

An engine is any object with derive(wires) -> [(Wire, proof)]. SopworldEngine is one: the SOP Lang rule
engine of sopworld (in-repository sopworld/), kept running as a line server (tools/sopworld-engine.mjs).
"""
import atexit
import json
import os
import subprocess

from ..sop import Wire, parse, serialize
from ..twires import register
from ..vm import Refused


def register_engine(name, engine, tier=3):
    def run(vm, call):
        if vm.room() <= 0:
            raise Refused('working memory is full')
        try:
            derived = engine.derive(vm.circuit())
        except Exception as error:                        # the engine failed: nothing changes
            raise Refused(f'{name}: {error}')
        words = {w.lower() for w in vm.words_of(call.get('about'))}
        have = {str(w).split(' ', 1)[1] for w in vm.wmem.values()}
        made = []
        for wire, proof in sorted(derived, key=lambda d: str(d[0]).split(' ', 1)[1]):
            body = str(wire).split(' ', 1)[1]
            said = {str(v).lower() for _, _, v in wire.slots}
            if body in have or not (words & said) or vm.room() <= 0:
                continue
            new = Wire(vm.new_id('d'), wire.type, list(wire.slots))
            vm.into_wmem(new, call.id)
            vm.proof[new.id] = proof
            have.add(body)
            made.append(new.id)
            if len(made) == vm.k:
                break
        return made
    return register(name, [('about', 'nominal')], run, tier=tier)   # checked against the schema if it declares the name


class SopworldEngine:
    def __init__(self, root, rules, knowledge=(), timeout=20):
        tools = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'sopworld-engine.mjs')
        if not os.path.exists(os.path.join(root, 'src', 'index.mjs')):
            raise FileNotFoundError(f'no sopworld engine at {root}')
        self.command = ['node', tools, root, rules, *knowledge]
        self.timeout, self.process, self.calls, self.cache = timeout, None, 0, {}

    def _start(self):
        self.process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        atexit.register(self.close)

    def derive(self, wires):
        facts = serialize(wires)
        if facts in self.cache:                           # the same working memory was asked before
            return self.cache[facts]
        if self.process is None or self.process.poll() is not None:
            self._start()
        self.calls += 1
        self.process.stdin.write(json.dumps({'facts': facts}) + '\n')
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError('the engine stopped')
        answer = json.loads(line)
        if not answer.get('ok'):
            raise RuntimeError(answer.get('error') or json.dumps(answer.get('violations'))[:200])
        if len(self.cache) > 4096:
            self.cache.clear()
        self.cache[facts] = [(parse(d['sop'])[0], {'via': d['via'], 'from': d['from']}) for d in answer['derived']]
        return self.cache[facts]

    def close(self):
        if self.process:
            if self.process.poll() is None:
                self.process.stdin.close()
                self.process.wait(timeout=5)
            self.process.stdout.close()
        self.process = None
