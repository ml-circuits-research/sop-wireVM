# wirevm-dialogue-returns

Pair original and interleaved training contexts for both small models, including first mentions on large boards.

## parameters

```json
{
  "root": {"type":"path"},
  "venv": {"type":"path"}
}
```

## command

```bash
exec bash experiments/world_context/detour_job.sh ${venv}
```

## resources

```json
{
  "cwd":"${root}",
  "mode":"exclusive",
  "memGiB":64,
  "stallMinutes":30,
  "progress":"^(?:wirevm |training |trained |evaluated |selected |toolVSS |wireVSS |[^ ]+-(?:toolVSS|wireVSS) ).{0,100}",
  "priority":"normal"
}
```

## inputs

```json
{"runner":"experiments/world_context/detour_job.sh","trainer":"experiments/world_context/experiment.py","recipe":"experiments/world_context/detour_trial.py","materializer":"experiments/world_context/detour_bank.py","prior":"experiments/world_context/steps.py","baseline":"experiments/world_context/retention.py","inputs":"experiments/world_context/results/detour-input.json","bank":"experiments/augmentation/bank.py","circuits":"experiments/editor/circuits/dataset.json"}
```

## outputs

```json
["../external-data/wirevm/diagram-dialogue/references-round/world-context/runs/returns.json"]
```

## checks

```json
[{"type":"json","path":"../external-data/wirevm/diagram-dialogue/references-round/world-context/runs/returns.json"}]
```
