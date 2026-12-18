import csv
import json
import unittest
from catalog import HERE,index_cases,classify,markers,tag_prior,sha


class Coverage(unittest.TestCase):
    def match(self,ops,calls,clock=0,n=5,q=0,past=()):
        prior=[]
        tag_prior(prior,past)
        flags=markers(tuple(ops),calls,prior,clock,n,q,0,0)
        with (HERE/'cases.csv').open() as f:return classify(flags,index_cases(csv.DictReader(f)))

    def test_dont_count_operations_as_intentions(self):
        self.assertNotIn('two-reports',self.match(['frame-lookup','dialog-report'],[{},{}],q=2))
        self.assertNotIn('outbound-star',self.match(['draw-arrow']*2,[dict(to=3,**{'from':2})]*2))
        self.assertIn('outbound-star',self.match(['draw-arrow']*2,[{'from':2,'to':3},{'from':2,'to':4}]))
        self.assertNotIn('joint',self.match(['frame-set'],[{}],10,100))
        self.assertNotIn('joint',self.match(['frame-set'],[{}],9,101))
        self.assertIn('joint',self.match(['frame-set'],[{}],10,101))
        self.assertIn('arrow-edit-detour',self.match(['draw-complete-link'],[{}],2,past=[
            '@t1 tool.draw-ask-link','@t1 tool.draw-set']))

    def test_review_snapshot(self):
        d=HERE/'results'
        info=json.loads((d/'manifest.json').read_bytes())
        self.assertEqual(info['registry'],sha(HERE/'cases.csv'))
        for path,digest in info['artifacts'].items():self.assertEqual(digest,sha(d/path))
        with (d/'coverage.csv').open() as f:
            by_key={(r['case'],r['split']):r for r in csv.DictReader(f)}
        with (HERE/'cases.csv').open() as f:labels={r['id'] for r in csv.DictReader(f)}
        for p,n in info['counts'].items():
            self.assertEqual(int(by_key['all',p]['requests']),n)
            for key in labels:
                r=by_key[key,p]
                self.assertLessEqual(int(r['both']),min(int(r['previous_10']),int(r['world_over_100'])))
                for field in ('distinct_text','distinct_world','source_sessions','seen_train_text'):
                    self.assertLessEqual(int(r[field]),int(r['requests']))
        with (d/'programs.csv').open() as f:
            rows=list(csv.DictReader(f))
            for name,count in info['counts'].items():
                self.assertEqual(sum(int(r[name]) for r in rows),count)


if __name__=='__main__':unittest.main()
