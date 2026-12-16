source experiments/language_core/env.sh
export LCL=experiments/local_frames LDATA="$B/local-frames"
export PYTHONPATH="$LCL:$PYTHONPATH"
mkdir -p "$LDATA"
