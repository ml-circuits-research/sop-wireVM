// Explicit candidate catalog. The baseline and the first translation stay reproducible.
import {load} from './load.mjs'
import {roles} from '../../browser/identity.mjs'
import {compileMenu} from '../../browser/policy-contract.mjs'
import {menu} from './frames.mjs'
export function combined(c,options={}){
  const lib=load(c,options)
  const host=roles(c,lib)
  lib.extra=Object.keys(lib.profile.fields).filter(t=>t.startsWith('tool.identity-'))
  options.library?.(lib)
  lib.config.compactDeclarations=options.compactDeclarations??true
  lib.config=compileMenu(lib.config,menu(c,lib),lib.profile)
  return {host,lib}
}
