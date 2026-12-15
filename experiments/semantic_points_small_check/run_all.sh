#!/bin/bash
# Semantic-points, small check: every run reported in README.md, one after another (CPU, about 10 minutes each).
#   SP_DATASET=/path/to/sop-llm-dataset/dataset SP_OUT=out SP_NLTK=/path/to/nltk_data bash run_all.sh
set -e
cd "$(dirname "$0")"
export SP_OUT="${SP_OUT:-out}"
mkdir -p "$SP_OUT"
python3 -I extract.py scale-soda-0000,scale-soda-0001,scale-soda-0002 scale-soda-0120
python3 -I tfidf_control.py
python3 -I run.py wnco     --objective rank    --epochs 5                              # roles + WordNet + co-occurrence, ranking
python3 -I run.py id       --objective rank    --epochs 5                              # roles, one fixed code per word
python3 -I run.py bag-wnco --objective rank    --epochs 5                              # same words, no roles
python3 -I run.py wnco     --objective regress --epochs 5                              # closeness to the true point
python3 -I run.py wnco     --objective rank    --epochs 5 --seed 2 --tag wnco-seed2
python3 -I run.py id       --objective rank    --epochs 5 --seed 2 --tag id-seed2
for k in 16 64 8; do                                                                   # learned low-dimensional code
  python3 -I run.py wnco --objective rank --epochs 5 --code $k --tag wnco-code$k
done
