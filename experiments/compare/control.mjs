import {createInterface} from 'node:readline'
import {catalog} from '../editor/current-catalog.mjs'
import {decode} from '../schema_tools/load.mjs'
import {paired} from './scoring.mjs'
let sessions=0,turns=0
for await(const line of createInterface({input:process.stdin})){
  const values=await paired({host:catalog,parse:decode},null,JSON.parse(line))
  sessions++
  turns+=values.length
}
if(sessions!==240||turns!==2880)throw Error('Wrong paired panel size')
console.log({sessions,turns})
