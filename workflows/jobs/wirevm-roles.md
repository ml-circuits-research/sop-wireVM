# wirevm-roles

Train both local policies from their original initialization with sourced role observations. Use the existing two-pass models as frozen controls. Select on full autonomous development only.

## parameters

```json
{
  "root": {"type":"path"},
  "venv": {"type":"path"}
}
```

## command

```bash
exec bash experiments/role-observations/role-job.sh ${venv}
```

## resources

```json
{
  "cwd":"${root}",
  "mode":"exclusive",
  "memGiB":48,
  "stallMinutes":30,
  "progress":"^(?:wirevm |training |trained |evaluated |selected ).{0,100}",
  "priority":"normal"
}
```

## inputs

```json
{
  "runner":"experiments/role-observations/role-job.sh",
  "trainer":"experiments/role-observations/fit_roles.py",
  "evaluator":"experiments/role-observations/evaluate-roles.mjs",
  "controls":"experiments/role-observations/control-roles.json",
  "edition":"experiments/role-observations/training-input.json",
  "verification":"../external-data/wirevm/diagram-dialogue/references-round/role-observations/training-input/verification.json",
  "circuits":"experiments/editor/circuits/dataset.json"
}
```

## outputs

```json
["../external-data/wirevm/diagram-dialogue/references-round/role-observations/twice-731/completed.json"]
```

## checks

```json
[{"type":"json","path":"../external-data/wirevm/diagram-dialogue/references-round/role-observations/twice-731/completed.json"}]
```
