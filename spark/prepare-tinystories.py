"""TinyStories (GPT-4 version) as one JSON object per line: {"text": a story}. Licence CDLA-Sharing-1.0
(https://huggingface.co/datasets/roneneldan/TinyStories). Needs network access and huggingface_hub.

  python3 spark/prepare-tinystories.py --out runs/corpora/tinystories-train.jsonl [--limit 100000]
"""
import argparse
import json
import os

from huggingface_hub import hf_hub_download


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--file', default='TinyStoriesV2-GPT4-train.txt')
    ap.add_argument('--limit', type=int)
    a = ap.parse_args()
    path = hf_hub_download('roneneldan/TinyStories', a.file, repo_type='dataset')
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    n = 0
    with open(path, encoding='utf-8') as src, open(a.out, 'w') as dst:
        story = []
        for line in src:
            if line.strip() == '<|endoftext|>':
                text = ' '.join(l.strip() for l in story if l.strip())
                if text:
                    dst.write(json.dumps({'text': text}) + '\n')
                    n += 1
                    if a.limit and n >= a.limit:
                        break
                story = []
            else:
                story.append(line)
    print(n, 'stories ->', a.out)


if __name__ == '__main__':
    main()
