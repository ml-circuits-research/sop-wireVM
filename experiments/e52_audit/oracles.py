"""Intervene at projection, storage/retrieval and action choice without altering the source readings."""
import json
from collections import Counter
from memory import scenarios,clone,MODEL,READ,open_chat,ROOT
from wirevm.tools.dialogue import emit
from wirevm.tools.toolvss import ToolVM


class Oracle(ToolVM):
    def step(self,call):
        ids=super().step(call)
        claim=self.kb.get('oracle_claim')
        if call.type=='tool.resolve' and claim:
            who,field,value=claim
            # Replace only the projected claim result after executing resolve.
            # No operation scores or utterance syntax change before resolving.
            for wid in ids:
                self.wmem.pop(wid)
                self.origin.pop(wid)
            return [emit(self,call,'claim',owner=who,field=field,content=value)]
        if call.type=='tool.recall' and 'oracle_index' in self.kb:
            query=self.wmem[call.get('source')]
            match=self.kb['oracle_index'].get((query.get('owner'),query.get('field')))
            if match:
                for wid in ids:
                    self.wmem.pop(wid)
                    self.origin.pop(wid)
                return [emit(self,call,'row',origin=match[0],content=match[1])]
        return ids


def run():
    bot=open_chat(MODEL,strategy='toolVSS')
    bot.machine=Oracle
    report={}
    solve=bot.model.solve
    for mode in ('slots','index','plan','slots_plan','index_plan','all'):
        result=Counter()
        for facts,queries in scenarios('wording',100):
            bot.reset()
            index={}
            def act(bot,text,claim=None):
                bot.kb.pop('oracle_index',None)
                bot.kb.pop('oracle_claim',None)
                if claim and mode in ('slots','slots_plan','all'):
                    bot.kb['oracle_claim']=claim
                if not claim and mode in ('index','index_plan','all'):
                    bot.kb['oracle_index']=index
                def prescribed(vm,max_steps):
                    ops=['resolve','note'] if claim else ['resolve','recall','select']
                    for op in ops+['vary','say','halt']:
                        matches=vm.candidates(['tool.'+op])
                        if len(matches)!=1:
                            return
                        name,args=matches[0]
                        vm.step(vm.call(name,**args))
                bot.model.solve=prescribed if 'plan' in mode or mode=='all' else solve
                return bot.respond(dict(circuits=[READ[text]]))['text']
            for n,(text,_,claim) in enumerate(facts):
                act(bot,text,claim)
                who,k,v=claim
                index[who,k]=(f'original{n}',v)
                result['stored']+=int(any(w.type=='dialog.record' and w.get('owner')==who and
                    w.get('field')==k and w.get('content')==v for w in bot.history.values()))
            hits=[]
            for text,expected,_ in queries:
                branch=clone(bot)
                got=act(branch,text)
                hits.append(got==expected and branch.evidence is not None)
            result['single']+=sum(hits)
            result['both']+=int(all(hits))
        report[mode]=result
        print(mode,result,flush=True)
    (ROOT/'oracles.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    run()
