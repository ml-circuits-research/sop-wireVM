"""Reading: text in, a circuit of the syntax schema out. The analysis is not done here.

Every circuit this repository uses comes from soplang-nlu: a strategy of that library reads the text, and the
library's own check (validateSyntax: the syntax schema, and every word of the text exactly once) accepts the
circuit before it is returned. This module only carries texts to the library (through tools/read-problems.mjs)
and keeps what came back, so that a text is read once:

  readings/*.jsonl.gz    readings kept in the repository: the texts the tests need, so that they run on a machine
                         without Node, soplang-nlu or a parser
  runs/readings/*.jsonl  readings made on this machine (ignored by git)

A stored reading names its reader, so a change of reader never serves a stale circuit. Settings:

  SOPLANG_NLU_ROOT   the soplang-nlu checkout (needed only for a text that is not stored)
  WIREVM_READER      the strategy: spacy-direct (default; needs Python with spaCy and en_core_web_sm), brainvss,
                     rvss, combvss (need soplang-nlu's trained models)
"""
import glob
import gzip
import json
import os
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEPT = os.path.join(ROOT, 'readings')
LOCAL = os.path.join(ROOT, 'runs', 'readings')
# strategy name -> (module inside soplang-nlu, its export)
STRATEGIES = {'spacy-direct': ('strategies/spacy-direct/index.mjs', 'spacyDirect'),
              'brainvss': ('strategies/brainvss/index.mjs', 'brainvss'),
              'rvss': ('strategies/rvss/index.mjs', 'rvss'),
              'combvss': ('strategies/combvss/index.mjs', 'combvss')}


class ReaderUnavailable(RuntimeError):
    """A text has no stored reading and soplang-nlu cannot be run here."""


def reader_name():
    return os.environ.get('WIREVM_READER', 'spacy-direct')


class Readings:
    """The store of readings of one reader: {text: circuit or None}. None is a text the reader gave no valid
    circuit for; that is a reading too, and it is kept so the text is not tried again."""

    def __init__(self, reader=None):
        self.reader = reader or reader_name()
        self.known = {}
        self.fresh = 0
        self.asked = set()
        self.lock = threading.Lock()
        for path in sorted(glob.glob(os.path.join(KEPT, '*.jsonl.gz'))) + sorted(glob.glob(os.path.join(LOCAL, '*.jsonl'))):
            with (gzip.open(path, 'rt') if path.endswith('.gz') else open(path)) as fh:
                for line in fh:
                    row = json.loads(line)
                    if row['reader'] == self.reader:
                        self.known[row['text']] = row['sop']

    def read(self, texts, jobs=1, chunk=2000):
        """Circuits for the texts, in order. Texts not stored are read by soplang-nlu, in one batch, or with
        jobs > 1 in chunks by that many reader processes at once (for corpora, on a machine with many cores)."""
        self.asked.update(texts)
        missing = [t for t in dict.fromkeys(texts) if t not in self.known]
        if missing and jobs <= 1:
            self._ask(missing)
        elif missing:
            parts = [missing[i:i + chunk] for i in range(0, len(missing), chunk)]
            with ThreadPoolExecutor(jobs) as pool:
                list(pool.map(self._ask, parts))
        return [self.known[t] for t in texts]

    def _ask(self, texts):
        nlu = os.environ.get('SOPLANG_NLU_ROOT')
        if not nlu or self.reader not in STRATEGIES:
            raise ReaderUnavailable(
                f'{len(texts)} texts have no stored reading by "{self.reader}" (first: {texts[0]!r}). '
                'Set SOPLANG_NLU_ROOT to a soplang-nlu checkout so that it can read them.')
        module, export = STRATEGIES[self.reader]
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = os.path.join(tmp, 'in.jsonl'), os.path.join(tmp, 'out.jsonl')
            with open(src, 'w') as fh:
                for text in texts:
                    fh.write(json.dumps({'text': text}) + '\n')
            done = subprocess.run(['node', os.path.join(ROOT, 'tools', 'read-problems.mjs'), '--nlu', nlu, '--in', src,
                                   '--out', dst, '--field', 'text', '--strategy-module', os.path.join(nlu, module),
                                   '--strategy-export', export], capture_output=True, text=True)
            if done.returncode != 0:
                raise ReaderUnavailable(f'soplang-nlu ({self.reader}) failed: {done.stderr.strip()[-400:]}')
            rows = [json.loads(line) for line in open(dst)]
        with self.lock:
            os.makedirs(LOCAL, exist_ok=True)
            with open(os.path.join(LOCAL, self.reader + '.jsonl'), 'a') as fh:
                for row in rows:
                    self.known[row['text']] = row['sop']
                    fh.write(json.dumps({'reader': self.reader, 'text': row['text'], 'sop': row['sop']}) + '\n')
            self.fresh += len(rows)

    def keep(self, texts, name):
        """Write the readings of these texts to readings/<name>.jsonl.gz, to be kept in the repository."""
        os.makedirs(KEPT, exist_ok=True)
        with gzip.open(os.path.join(KEPT, name + '.jsonl.gz'), 'wt') as fh:
            for text in sorted(set(texts)):
                fh.write(json.dumps({'reader': self.reader, 'text': text, 'sop': self.known[text]}) + '\n')


_STORES = {}


def read(texts, jobs=1):
    """Circuits (or None) for the texts, by the current reader; jobs: reader processes at once."""
    name = reader_name()
    if name not in _STORES:
        _STORES[name] = Readings(name)
    return _STORES[name].read(texts, jobs=jobs)


def store():
    read([])
    return _STORES[reader_name()]


def keep_tests():
    """Run the tests, then write every reading they asked for to readings/tests.jsonl.gz. Run it, with
    SOPLANG_NLU_ROOT set, after a change that makes the tests read new texts:  python3 -m wirevm.reading"""
    import unittest
    result = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.discover(os.path.join(ROOT, 'tests'), pattern='test_*.py'))
    kept = store()
    kept.keep(kept.asked, 'tests')
    print(f'{len(kept.asked)} readings kept in readings/tests.jsonl.gz ({kept.fresh} read now by {kept.reader})')
    return result.wasSuccessful()


if __name__ == '__main__':
    from wirevm import reading as _this            # the module the rest of the code imports, not this script's copy
    raise SystemExit(0 if _this.keep_tests() else 1)
