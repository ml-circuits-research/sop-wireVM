# wirevm-selected-audit

Read the six selected checkpoints on development and verify quantized parity. No optimization or deployment.

## parameters

```json
{
  "root": {"type":"path"},
  "venv": {"type":"path"}
}
```

## command

```bash
exec bash experiments/references/audit-job.sh ${venv}
```

## resources

```json
{
  "cwd":"${root}",
  "mode":"exclusive",
  "memGiB":48,
  "stallMinutes":30,
  "progress":"^wirevm .{0,120}",
  "priority":"normal"
}
```

## inputs

```json
{"runner":"experiments/references/audit-job.sh","audit":"experiments/references/selected_audit.py","ranking":"experiments/references/tuples.py"}
```

## outputs

```json
["../external-data/wirevm/diagram-dialogue/references-round/pointer-audit-731.json"]
```

## checks

```json
[{"type":"json","path":"../external-data/wirevm/diagram-dialogue/references-round/pointer-audit-731.json"}]
```
