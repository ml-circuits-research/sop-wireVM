#!/bin/bash
set -euo pipefail
source experiments/effects/env.sh
if [[ ! -f "$EFFECT_PARENT" ]]; then
    python -m experiments.e66_reactions.assemble_reactions
fi
# Check the original digests even on a cold cache.
digest=$(sha256sum experiments/discourse/source.json)
python experiments/discourse/source.py
echo "$digest" | sha256sum --check
python experiments/transport/reserve.py
case ${1:-} in
    --fit) bash "$P/redacted.sh" ;;
    --prior)
        mkdir -p "$E82"
        python experiments/e82_destinations/observations.py prepare read
        python "$P/reference.py"
        OMP_NUM_THREADS=6 "${FIT_PYTHON:-python}" "$P/learn_axes.py"
        python "$P/project.py"
        python "$P/measure.py"
        exit 0 ;;
    '') ;;
    *) echo 'expected --fit, --prior or no option' >&2; exit 1 ;;
esac
frozen=$(sha256sum "$P"/{dev,test}-decisions.json)
python "$P/automatic.py" dev test
echo "$frozen" | sha256sum --check
python "$P/score_automatic.py"
python "$P/live.py" --check
python "$P/observable.py"
python "$P/verify.py"
