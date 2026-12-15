"""Keep document coordinates and explicitly supplied attributions outside active session facts."""
from hashlib import sha256
from .. import VM,reading
from ..sop import Wire,STR,ATOM,REF


def document(uri,text,spans,reader=None):
    """Spans must come from the source. Preserve gaps such as paragraph separators."""
    digest=sha256(text.encode()).hexdigest()
    key='src'+sha256((uri+'\0'+digest).encode()).hexdigest()
    result={key:Wire(key,'dialog.source',[('uri',STR,uri),('digest',STR,digest)])}
    last=0
    snippets=[]
    for start,end in spans:
        if not last<=start<end<=len(text):
            raise ValueError('passage outside source or out of order')
        snippets.append(text[start:end])
        last=end
    for i,((start,end),sop) in enumerate(zip(spans,(reader or reading.Readings('rvss')).read(snippets),strict=True)):
        if not sop:
            raise ValueError(f'unreadable passage {i}')
        pid=f'{key}.p{i}'
        members=VM(ctxt=result,name=pid).remember(sop)
        result[pid]=Wire(pid,'dialog.passage',[('source',REF,key),('index',ATOM,str(i)),
             ('start',ATOM,str(start)),('end',ATOM,str(end))]+[('member',REF,m) for m in members])
    return result


def attribute(graph,passage,statement,agent,mode,parent=None):
    """Record an annotation. No automatic claim about the identity of a quoted speaker."""
    if (graph[passage].type!='dialog.passage' or statement not in graph[passage].all('member')
            or graph[statement].type!='syntax.clause'):
        raise ValueError('statement must belong to its passage')
    if not agent or mode not in {'asserted','reported','quoted','denied','question','uncertain'}:
        raise ValueError('need author and attribution mode')
    links=[('passage',REF,passage),('statement',REF,statement),('agent',STR,agent),('mode',ATOM,mode)]
    if parent is not None:
        if graph[parent].type!='dialog.attribution' or graph[parent].get('passage')!=passage:
            raise ValueError('invalid enclosing attribution')
        links.append(('parent',REF,parent))
    key=f'{passage}.a{len(graph)}'
    graph[key]=Wire(key,'dialog.attribution',links)
    return key
