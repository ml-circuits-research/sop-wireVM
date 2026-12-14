#!/usr/bin/env bash
set -euo pipefail
export SOPLANG_NLU_ROOT=${SOPLANG_NLU_ROOT:-../soplang-nlu}
export WIREVM_READER=${WIREVM_READER:-spacy-direct}
export SOP_NLU_SYNTAX_MODEL=${SOP_NLU_SYNTAX_MODEL:-en_core_web_lg}
D=${WIREVM_DATA:-../external-data/wirevm}
build() {
    time python3 -m wirevm.textdata build --name "$1-$VERSION" "$2" "$D/$3.jsonl" --licence "$4" --limit "$5" --jobs "${JOBS:-16}"
}
if [[ "$WIREVM_READER" == rvss ]]; then
    VERSION=pilot
    build soda --dialogues soda CC-BY-4.0 2000
    build smoltalk --dialogues smoltalk Apache-2.0 80
    build stories --corpus tinystories CDLA-Sharing-1.0 200
else
    VERSION=${VERSION:-spacy-v1}
    build soda --dialogues soda CC-BY-4.0 20000
    build smoltalk --dialogues smoltalk Apache-2.0 2000
    build stories --corpus tinystories CDLA-Sharing-1.0 2000
fi
