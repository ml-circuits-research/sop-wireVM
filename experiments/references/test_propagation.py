"""CPU structural tests. No learned model or corpus labels."""
import json
from pathlib import Path
import subprocess,unittest
import torch
from propagation import propagate

class Paths(unittest.TestCase):
    def setUp(self):
        # view -> handle, view -> endpoint, an unrelated item
        self.x=torch.tensor([[[1.,3.],[2.,1.],[5.,2.],[9.,1.]]])
        self.graph=torch.tensor([[1,1],[0,2],[1,2]])
        self.maps=torch.nn.Embedding.from_pretrained(torch.tensor([
            [0.,0.],[0.,0.],[.1,.2],[.3,.4],[.5,.6],[.7,.8]]),freeze=False)
    def test_distance_and_direction(self):
        y=self.x.clone()
        y[0,2]+=1
        for passes in (1,2):
            a,b=[propagate(x,self.graph,self.maps,passes) for x in (self.x,y)]
            self.assertTrue(torch.equal(a[0,3],self.x[0,3]))
            delta=torch.zeros(2) if passes==1 else self.maps.weight[3]*self.maps.weight[4]
            torch.testing.assert_close(b[0,0]-a[0,0],delta)
        b[0,0].sum().backward()
        self.assertTrue(all(self.maps.weight.grad[k].abs().sum()>0 for k in (3,4)))
    def test_one_pass_matches_the_original_and_requests_stay_separate(self):
        stacked=torch.cat((self.x,self.x*2))
        g=torch.cat((self.graph,self.graph+torch.tensor([[4],[4],[0]])),dim=1)
        src,dest,role=g
        x=stacked.flatten(0,1)
        delta=torch.zeros_like(x)
        delta.index_add_(0,src,x[dest]*self.maps(2*role))
        delta.index_add_(0,dest,x[src]*self.maps(2*role+1))
        self.assertTrue(torch.equal(propagate(stacked,g,self.maps,1),(x+delta).view_as(stacked)))
        for n in (1,2):
            both=propagate(stacked,g,self.maps,n)
            separate=propagate(self.x,self.graph,self.maps,n)
            torch.testing.assert_close(both[:1],separate)
            torch.testing.assert_close(both[1:],2*separate)

    def test_js_equivalence(self):
        script="""
import {messages} from './propagation.mjs'
const [xs,maps,g]=JSON.parse(process.argv[1])
const rows=xs.map(x=>({x:Float32Array.from(x),edges:[]}))
g[0].forEach((src,i)=>rows[src].edges.push([g[1][i],g[2][i]]))
const output=[]
for(const n of [1,2]){
  const changes=messages(rows,new Map([[1,1],[2,2]]),k=>maps[k],n)
  output.push(rows.map(({x},i)=>Array.from(x.map((v,j)=>v+(changes.get(i)?.[j]??0)))))
}
console.log(JSON.stringify(output))
"""
        raw=json.dumps([self.x[0].tolist(),self.maps.weight.tolist(),self.graph.tolist()])
        result=json.loads(subprocess.check_output(['node','--input-type=module','-e',script,raw],
                          cwd=Path(__file__).parent))
        for n,rows in enumerate(result,1):
            torch.testing.assert_close(propagate(self.x,self.graph,self.maps,n)[0],torch.tensor(rows))
    def test_zero_edges_and_bad_depth(self):
        for n in (1,2):
            self.assertTrue(torch.equal(propagate(self.x,self.graph[:,:0],self.maps,n),self.x))
        with self.assertRaises(ValueError):propagate(self.x,self.graph,self.maps,0)

if __name__=='__main__':unittest.main()
