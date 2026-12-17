// Syntax-tree scan. Report terms, not a digest, so reviewers can see exactly what changed.
import {parse} from 'acorn'
import {readFileSync} from 'node:fs'

export function inventory(text){
  const rows=[]
  function visit(x){
    if(!x||typeof x!=='object')return
    const literal=v=>v?.type==='Literal'&&typeof v.value==='string'
    let values=[]
    if(x.type==="ArrayExpression"){
      values=x.elements.filter(literal).map(v=>v.value)
      if(x.elements.length>1&&x.elements.every(p=>p?.type==="ArrayExpression"&&literal(p.elements[0])))
        values=x.elements.map(p=>p.elements[0].value)
    }
    if(x.type==='ObjectExpression'){
      values=x.properties.filter(p=>!p.computed&&p.type==='Property')
        .map(p=>{
          const key=p.key.name??p.key.value
          return literal(p.value)?key+'='+p.value.value:key
        }).filter(v=>typeof v==='string')
      // Plain object shapes with dynamic values are not language dictionaries.
      if(!x.properties.some(p=>literal(p.value)||literal(p.key)))values=[]
    }
    if(x.type==='CallExpression'&&x.callee.property?.name==='split'&&literal(x.callee.object))
      values=[x.callee.object.value,'split']
    if(x.regex&&/[a-z]{2,}\|[a-z]{2,}/i.test(x.regex.pattern))values=[x.regex.pattern,'pattern']
    if(values.length>=2)rows.push([x.loc.start.line,values])
    for(const child of Object.values(x))if(child&&typeof child==='object')visit(child)
  }
  visit(parse(text,{ecmaVersion:'latest',sourceType:'module',locations:true}))
  return rows
}
if(process.argv[1]===import.meta.filename){
  const files=process.argv.slice(2)
  console.log(JSON.stringify(Object.fromEntries(files.map(path=>[path,inventory(readFileSync(path,'utf8'))]))))
}
