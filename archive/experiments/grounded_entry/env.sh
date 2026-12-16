source experiments/argument_sources/env.sh
export GND=experiments/grounded_entry GDATA="$B/grounded-entry"
export PYTHONPATH="$GND:$PYTHONPATH"
mkdir -p "$GDATA"
