// Use the publisher's own relation between private goals and objective rows.
// These rows are checked offline and never go to the policy.
import {readFileSync} from 'node:fs'
import {tables} from '../../simulated_conversation/export.mjs'

const goals=JSON.parse(readFileSync(0,'utf8'))
const config={prompts:{},assistant:{},human:{}}
const rows=goals.map((goal,index)=>({goal,turns:[],
  summary:{retained:true,id:String(index),family:goal.family,unique:{}}}))
console.log(JSON.stringify(tables(config,rows).objectives))
