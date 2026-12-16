#!/usr/bin/env bash
set -euo pipefail
base=${WIREVM_DATA:-../external-data/wirevm}
target="$base/../enwiki-2023-11-01"
mkdir -p "$target" "$base/e31"
exec 9>"$base/e31/fetch.lock"
flock -n 9 || exit 1
exec >>"$base/e31/fetch.log" 2>&1
trap 'echo "$?" >"$base/e31/fetch.status"' EXIT
echo running >"$base/e31/fetch.status"
revision=b04c8d1ceb2f5cd4588862100d08de323dccfbaa
url="https://huggingface.co/datasets/wikimedia/wikipedia/resolve/$revision/20231101.en"
for i in $(seq 1 10); do
    file=$(printf 'train-%05d-of-00041.parquet' "$i")
    out="$target/enwiki-20231101-$file"
    test "$(df -Pk "$target"|awk 'END {print $4}')" -gt 31457280
    if [[ ! -f "$out" ]]; then
        curl --proto '=https' --proto-redir '=https' --retry 3 -fLsS --max-time 600 "$url/$file" -o "$out.part"
        python -c 'import sys,pyarrow.parquet as pq; p=pq.ParquetFile(sys.argv[1]); assert p.metadata.num_rows>10000 and set(p.schema.names)>={"text","title","id","url"}' "$out.part"
        mv -n "$out.part" "$out"
    fi
    sha256sum "$out"
done
