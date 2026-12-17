import {execFileSync} from 'node:child_process'
// Build from live SOP files. A catalog from an earlier release must fail this check.
export const catalog=JSON.parse(execFileSync('python3',['-c',
  'import json;from wirevm.tools.runtime import _catalog;print(json.dumps(_catalog()))'],
  {maxBuffer:16*1024*1024}))
