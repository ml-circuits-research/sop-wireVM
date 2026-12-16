"""Run the E38 pilot locally. python -m wirevm.dialogue reads one user turn per line."""
import csv
import io
import sys
import zipfile
from pathlib import Path

from . import reading, Refused
from .corpus import multiline
from .model import Model
from .tools import dialogue as tools


class Session:
    def __init__(self, archive=None):
        self.history={}
        self.index=0
        self.reader=reading.Readings('rvss')
        self.kb={'certified':{},'phrases':{}}
        with zipfile.ZipFile(archive or tools.ROOT/'models/dialogue-e38.zip') as data:
            if data.read('lexicon.csv')!=(tools.ROOT/'worlds/dialogue/lexicon.csv').read_bytes():
                raise ValueError('this checkpoint needs its matching lexicon')
            self.model=Model.load(io.BytesIO(data.read('step.npz')))
            for row in csv.DictReader(data.read('certified.csv').decode().splitlines()):
                text=row['input']
                self.kb['certified'][text]=dict(sop=multiline(row['sop']),output=row['output'])
                if row['group']!='value':
                    self.kb['phrases'].setdefault(row['group'],[]).append(text)

    def reply(self,text):
        sop=self.reader.read([text])[0]
        if not sop:
            raise Refused('unreadable input')
        vm=tools.machine(self.kb,self.history,sop,self.index)
        self.model.solve(vm,max_steps=7)
        if not vm.halted:
            raise Refused('no verified output, history unchanged')
        key=next(w.get('text') for w in vm.wmem.values() if w.type=='dialog.ready')
        response=self.kb['certified'][key]['output']
        circuit=tools.commit(vm,self.history)
        self.index+=2
        return response,circuit,vm.trace


if __name__=='__main__':
    session=Session()
    for line in sys.stdin:
        try:
            output,circuit,calls=session.reply(line.strip())
            print(output,flush=True)
        except Refused as error:
            print(f'[abstained: {error}]',flush=True)
