"""Compare model-ready rows with the frozen parent. The demonstration must not depend on the board."""
import numpy as np
from shared import WORK,HERE,SPEC,fingerprint,digest,json,specification,BACKGROUNDS


def verify():
    parent=WORK.parent/'reference-dialogue'
    expected=specification()['training']['reference_parent']
    assert expected==digest((HERE/'references/dataset.json').read_text())
    def verified(filename):
        pair=[]
        for folder,stamp in ((parent,expected),(WORK,fingerprint())):
            with np.load(folder/filename) as archive:
                assert str(archive['digest'])==stamp
                pair.append({k:archive[k] for k in keys})
        return pair
    keys=['dev','gold','lens']
    before,after=verified('wires.npz')
    assert np.array_equal(before['dev'],after['dev'])
    assert np.array_equal(before['gold'][:,[0,2]],after['gold'][:,[0,2]])
    # State length changes physical addresses. The number of decisions per row remains fixed.
    assert np.array_equal(before['lens'][before['dev']],after['lens'][after['dev']])
    report=dict(parent=expected,overlay=fingerprint(),wire_rows=len(before['dev']),
                wire_decisions=len(before['gold']),wire_length_changed=int((before['lens']!=after['lens']).sum()))
    keys=['tokens','offsets','prefix','dev','input_contract']
    before,after=verified('gemma-data.npz')
    assert np.array_equal(before['dev'],after['dev'])
    assert str(before['input_contract'])==str(after['input_contract'])=='current-request-and-state'
    assert len(before['dev'])==report['wire_rows']
    n=changes=tokens=0
    for j,dev in enumerate(before['dev']):
        def parts(arr):
            start,end=arr['offsets'][j:j+2]
            mid=start+arr['prefix'][j]
            return arr['tokens'][start:mid],arr['tokens'][mid:end]
        old,target=parts(before)
        new,actual=parts(after)
        assert np.array_equal(target,actual)
        if dev:assert np.array_equal(old,new)
        else:
            changes+=int(not np.array_equal(old,new))
            tokens+=len(target)
            n+=1
    report.update(train=n,dev=len(before['dev'])-n,identical_train_target_tokens=tokens,
                  changed_train_inputs=changes,changed_dev_inputs=0)
    assert changes<=specification()['backgrounds']['turns']
    (SPEC.parent/'check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__=='__main__':
    assert BACKGROUNDS
    verify()
