"""Local interactive session. No dependencies on simulator goals, tests or recorded calls."""
from .drawing import Frame, Scene, menu, apply
from .drawing_svg import render
from .drawing_policy import Policy
from .terminal_choice import Model
from .drawing_scene import ROOT
from ..reading import Readings


class Session:
    def __init__(self,nodes=(),reader=None):
        self.scene=Scene.initial(nodes)
        self.reader=reader or Readings('rvss')
        self.choose=Policy(Model.load(ROOT/'models/toolVSS/drawing-wording.zip'))
        self.history=()
        self.pending=None

    @property
    def svg(self):
        return render(self.scene)

    def submit(self,text):
        sop,=self.reader.read([text])
        frame=(self.pending.answer(text,sop) if self.pending else
               Frame(self.scene,((text,sop),),history=self.history))
        self.pending=None
        trace=[]
        while True:
            choice=self.choose(frame,menu(frame))
            result=apply(frame,choice)
            trace.append((choice,result))
            if choice.op=='find' and not result.error:
                frame=result.frame
                continue
            if choice.op=='ask' and not result.error:
                self.pending=result.frame
            elif result.status=='valid':
                self.scene=result.frame.scene
                event=(tuple(s for s,_ in frame.messages),choice.key,result.message)
                self.history=(*self.history,event)
            return trace
