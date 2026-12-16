"""Produce the one comparison requested by the owner and reviewer."""
from costs import HERE,MODES,q


def fmt(number):
    return f'{number:.1f}'.removesuffix('.0').replace('.',',')


def display():
    data=q.load(HERE/'results.json')
    text=['| Politică | Prag minim | Dezv. complete | Multiple | Consultări greșite | Tranz. greșite | Test complete | Multiple | Consultări greșite | Tranz. greșite | SODA |',
          '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for m,name in zip(MODES,['Reper','Combinație','Doar consultări','Orice propunere'],strict=True):
        for j,cut in enumerate(data['cuts']):
            threshold=fmt(cut*100)+'%' if cut else 'publicat'
            cells=[name,threshold]
            for split in ('dev','test'):
                cells.extend(fmt(data[split][m][j][k]) for k in ('complete','multiple','wrong_read','wrong_tx'))
            cells.append(fmt(data['soda'][m][j]['social']))
            text.append('| '+' | '.join(cells)+' |')
    return '\n'.join(text)


if __name__=='__main__':
    print(display())
