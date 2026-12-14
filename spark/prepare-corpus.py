"""Corpora from the Hugging Face hub as the JSON lines wirevm.textdata reads. Use PyArrow for local Parquet files or the
datasets library for remote sources. Each run records nothing by itself: the licence goes to textdata's manifest with --licence.

  conversations, {"turns": [{"role", "text"}]}  -> python3 -m wirevm.textdata build --dialogues FILE
    soda       allenai/soda (CC-BY-4.0): 1.2M everyday conversations grounded in social common sense
    messages   HuggingFaceTB/smol-smoltalk (Apache-2.0): chat for models under 1B numbers; any {"messages"} set
  texts, {"text"}                               -> python3 -m wirevm.textdata build --corpus FILE
    text       any dataset with a text column (TinyStories, an encyclopedia, a domain's own documents)

  python3 spark/prepare-corpus.py soda allenai/soda --out ../external-data/wirevm/soda.jsonl --limit 200000
  python3 spark/prepare-corpus.py messages HuggingFaceTB/smol-smoltalk --out ../external-data/wirevm/smoltalk.jsonl
  python3 spark/prepare-corpus.py text roneneldan/TinyStories --out ../external-data/wirevm/tinystories.jsonl --limit 200000
"""
import argparse
import json
import os



def turns_of(kind, row):
    if kind == 'soda':
        names = list(dict.fromkeys(row['speakers']))
        return [{'role': f'speaker{names.index(s) + 1}', 'text': t} for s, t in zip(row['speakers'], row['dialogue'])]
    if kind == 'messages':
        return [{'role': m['role'], 'text': m['content']} for m in row['messages']]
    raise ValueError(kind)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('kind', choices=['soda', 'messages', 'text'])
    ap.add_argument('dataset')
    ap.add_argument('--split', default='train')
    ap.add_argument('--config')
    ap.add_argument('--field', default='text')
    ap.add_argument('--out', required=True)
    ap.add_argument('--limit', type=int)
    a = ap.parse_args()
    if a.dataset.endswith(".parquet"):
        from pyarrow.parquet import ParquetFile
        rows = (r for b in ParquetFile(a.dataset).iter_batches(batch_size=512) for r in b.to_pylist())
    else:
        from datasets import load_dataset
        rows = load_dataset(a.dataset, a.config, split=a.split, streaming=True)
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    n = 0
    with open(a.out, 'w') as fh:
        for row in rows:
            item = {'text': row[a.field]} if a.kind == 'text' else {'turns': turns_of(a.kind, row)}
            fh.write(json.dumps(item) + '\n')
            n += 1
            if a.limit and n >= a.limit:
                break
    print(n, 'rows ->', a.out)


if __name__ == '__main__':
    main()
