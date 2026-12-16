// Local integration probe with the shipped rVSS and editor UI path. The live site is unchanged.
import {stage} from '../../../../nlu-demo/tests/stage.mjs'
import {readFile,writeFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {createHash} from 'node:crypto'
const {chromium}=await import(process.env.PLAYWRIGHT_PATH?pathToFileURL(process.env.PLAYWRIGHT_PATH):'playwright-core')
const root=process.argv[2],modes=process.argv.slice(3)
if(!process.env.EDITOR_CANDIDATE||!modes.length)throw Error('Supply an offline candidate and response modes')
const tests=[
  ["My tutor is named Rosa.","My scarf's colour is gold.","She lives in Paris.","Where does Rosa live?"],
  ["My friend lives in Rome.","My meeting is on Monday.","Where does she live?","When is it?"],
  ["My lawyer lives in Rome.","My dentist lives in Paris.","My book is red.","Where does she live?","Select API.","I mean my lawyer."],
  ["My tutor lives in Rome.","My neighbor lives in Paris.","My book is red.","Where does she live?","Select API.","I mean my neighbor."],
  ["My name is Ada.","Your name is Borel.","What is my name?","What is your name?"],
  ["My book is red.","Where does she live?"]
]
const browser=await chromium.launch({executablePath:process.env.CHROMIUM??'/usr/bin/chromium',headless:true})
try{
  const page=await browser.newPage()
  await stage(page,root,modes)
  await page.route('**/build/wire/*.mjs*',async route=>{
    const file=new URL(route.request().url()).pathname.split('/').at(-1)
    const body=await readFile(new URL('../../../browser/'+file,import.meta.url))
    await route.fulfill({body,contentType:'application/javascript'})
  })
  await page.goto(root+'guide.html')
  for(const mode of modes){
    const results=await page.evaluate(async({mode,tests})=>{
      const {createSession}=await import('./session.mjs')
      const session=await createSession('rvss','browser',undefined,mode)
      const rows=[]
      try{
        for(const dialogue of tests){
          session.reset()
          const turns=[]
          for(const message of dialogue){
            const {text,program,status,command,trace}=await session.respond(message)
            if(command)throw Error('Unexpected shortcut')
            turns.push({message,text,program,status,trace})
          }
          rows.push(turns)
        }
      }finally{await session.close()}
      return rows
    },{mode,tests})
    const release=JSON.parse(await readFile(process.env.EDITOR_CANDIDATE+'/release.json'))
    const folder=process.env.WIREVM_EDITOR_BACKGROUNDS==='1'?'../backgrounds/':'./'
    const dataset=await readFile(new URL(folder+'dataset.json',import.meta.url))
    if(createHash('sha256').update(dataset).digest('hex')!==release.dataset)throw Error('Wrong comparison folder')
    await writeFile(new URL(folder+'comparison/'+mode+'-browser.json',import.meta.url),
      JSON.stringify({mode,dataset:release.dataset,catalog:release.archives.catalog.sha256,reader:'rvss',results},null,2)+'\n')
    for(const row of results)console.log(mode,row.map(x=>x.text).join(' | '))
  }
}finally{await browser.close()}
