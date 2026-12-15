"""Annotate the frozen misses with the literal sentence that supplied the target."""
import csv
from collections import Counter
from bootstrap import published
from stage_five import DOMAIN, ROOT, TARGET, json, table_data
from wirevm import corpus
from wirevm.tools.expectations import reply_literal


def report():
    result = json.loads(TARGET.read_text())
    lexicon = {r['tail']:set(r['relations'].split()) for r in table_data('lexicon')}
    counts = Counter((r['relation'], r['actual']) for r in published(DOMAIN, result['manifest_sha256']))
    mode = result['comparison']['baseline']
    with (ROOT/'stage5-misses.csv').open() as f:
        sample = list(csv.DictReader(f))
    snippets = {}
    for i in sorted({int(r['module']) for r in sample}):
        subset = {r['uid']:r for r in sample if int(r['module']) == i}
        for uid, _, ts in corpus.load(f'scale-soda-{i:04}'):
            if uid in subset:
                r = subset[uid]
                pos = int(r['turn'])
                assert ts[pos]['text'] == r['prompt'] and ts[pos+1]['text'] == r['reply']
                snippets[uid] = [t for t in ts[pos+1]['texts'] if lexicon.get(reply_literal(t)) == {r['actual']}]
                assert snippets[uid]
    lines = ['# E54 · 20 de ratări din etapa 5', '',
        'Am ordonat mesajele după numărul de ratări pentru aceeași formulare normalizată, apoi alfabetic. Am păstrat un singur exemplu pe conversație. [CSV-ul](stage5-misses.csv) conține răspunsurile integrale, numărul de apariții, modulul, conversația și poziția.',
        '', 'Coloana „Dovadă” arată propoziția din replica SODA care s-a potrivit literal cu o urmare asociată unei singure relații în datele de construcție. O etichetă unică poate fi greșită în context. De exemplu, „Same.” a primit eticheta de reacție, iar „Correct.” pe cea de atribut. „—” înseamnă că tabelul nu a prezis nicio relație. Aici nu s-au generat replici ale botului.', '',
        '| Nr. | Mesaj SODA | Dovadă din răspunsul SODA | Predicție | Etichetă automată |',
        '|---:|---|---|---|---|']
    for i, row in enumerate(sample,1):
        data = [str(i),row['prompt'],' '.join(snippets[row['uid']]),row['relation'] or '—',row['actual']]
        lines.append('| '+' | '.join(v.replace('|','\\|') for v in data)+' |')
    won = sum(n for (a,b), n in counts.items() if a == b != mode)
    lost = sum(n for (a,b), n in counts.items() if a != b == mode)
    absent = counts['',mode]
    assert won-lost == result['comparison']['endpoints']['relation']['difference']
    lines.extend(['','## De unde provin cele 46 de cazuri diferență','',
        f'Tabelul a avut dreptate singur în {won} de cazuri. Comparația constantă a avut dreptate singură în {lost}. Dintre acestea, în {absent} tabelul nu a dat nicio relație, iar în {lost-absent} a dat o altă relație. Conform protocolului toate cazurile lipsă contează ca ratări.'])
    (ROOT/'stage5-examples.md').write_text('\n'.join(lines)+'\n')


if __name__ == '__main__':
    report()
