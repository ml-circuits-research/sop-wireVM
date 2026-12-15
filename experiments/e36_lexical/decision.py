"""Apply the resource allocation rule only after the 36-module comparison."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent


def decide(paired, review, stable):
    assert paired['stage']==12 and paired['new_detail']['denominator']==896
    assert paired['e26']['denominator']==2633 and review['n']==stable['n']==131
    leads = dict(detail=paired['new_detail']['delta']>0,
                 history=paired['e26']['delta']>0,
                 preference=review['net_preference']>0, both_orders=stable['net_preference']>0)
    clear = dict(detail=paired['new_detail']['ci'][0]>0, preference=review['net_ci'][0]>0 and stable['net_ci'][0]>0)
    return dict(leads=leads, positive_lower_bound=clear,
                action='compare_16_and_48' if all(leads.values()) and any(clear.values()) else 'keep_control')


if __name__=='__main__':
    paired=json.loads((root/'paired-12.json').read_text())
    review=json.loads((root/'judgment-12.json').read_text())
    stable=json.loads((root/'judgment-12-stable.json').read_text())
    assert review['sha256']==stable['sha256']
    result=decide(paired,review,stable)
    (root/'decision-12.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
