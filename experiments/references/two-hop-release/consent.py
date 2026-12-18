"""Apply the UI-only reset confirmation on top of a staged model upgrade."""
import re
from hashlib import sha256
from pathlib import Path
from subprocess import check_output

ROOT = Path(__file__).resolve().parents[3]
SOURCE = 'fcc8d5d6'
URL = re.compile(r"(\./[\w./-]+\.mjs)(?:\?v=[\w.-]+)?")


def install(docs):
    app = 'experiments/compare/ui/'
    module = 'reset-consent.mjs'
    target = docs/'model-comparison'/module
    code = (ROOT/app/module).read_bytes()
    key = sha256(code).hexdigest()[:16]
    sources = {'chat.mjs':'demo/ui/chat.mjs'}
    for name in ('app.mjs', 'worker.mjs', 'studio.mjs'):
        sources['model-comparison/'+name] = app+name
    writes = {}
    for file,path in sources.items():
        release = (docs/file).read_text()
        imports = {m[1]:m[0] for m in URL.finditer(release)}
        def versioned(text):
            def url(match):
                if match[1].endswith('/'+module):
                    return match[1]+'?v='+key
                return imports[match[1]]
            return URL.sub(url,text).replace("new Option(m.mode+", "new Option(m.label??m.mode+")
        original = check_output(['git','-C',str(ROOT),'show',SOURCE+':'+path],text=True)
        if release != versioned(original):
            raise ValueError('Unexpected UI in '+file)
        writes[docs/file] = versioned((ROOT/path).read_text())
    with target.open('xb') as output:
        output.write(code)
    for path, text in writes.items():
        path.write_text(text)
    return {str(p.relative_to(docs)):sha256(p.read_bytes()).hexdigest() for p in [target,*writes]}
