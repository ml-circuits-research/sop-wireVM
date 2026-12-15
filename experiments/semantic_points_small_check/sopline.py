"""Parse one-line SOP circuits of the dataset: '@id type key=value ...' -> list of (id, type, [(key, kind, value)])."""
import re
TOK = re.compile(r'@(\w+) ([\w.\-]+)|([\w\-]+)=("(?:[^"\\]|\\.)*"|\$\w+|[^\s"]+)')

def parse(line):
    wires = []
    for m in TOK.finditer(line):
        if m.group(1):
            wires.append((m.group(1), m.group(2), []))
        elif wires:
            key, raw = m.group(3), m.group(4)
            if raw.startswith('"'):
                wires[-1][2].append((key, 'str', raw[1:-1].replace('\\"', '"')))
            elif raw.startswith('$'):
                wires[-1][2].append((key, 'ref', raw[1:]))
            else:
                wires[-1][2].append((key, 'atom', raw))
    return wires
