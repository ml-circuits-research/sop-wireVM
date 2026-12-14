import {test} from 'node:test'
import assert from 'node:assert/strict'
import {signature,loopInside,repeatedAnswer,repeatedCopy} from '../../browser/repetition.mjs'

test('punctuation and case do not hide a repeated sentence',()=>{
  assert.equal(signature('How ABOUT you?!'),signature('How about you.'))
  assert.notEqual(signature('I do not agree'),signature('I do agree'))
  assert.notEqual(signature('Código 42'),signature('Código 43'))
})
test('tripled phrases signal a loop while repeated words and paired phrases remain possible',()=>{
  assert.equal(loopInside('I think we should go, we should go, WE SHOULD GO!'),true)
  assert.equal(loopInside('It was a very, very long wait.'),false)
  assert.equal(loopInside('Go away, go away!'),false)
})
test('report old sentences even when extra text follows, ignoring short acknowledgments',()=>{
  assert.equal(repeatedAnswer(['Thanks!'],['Thanks!']),false)
  assert.equal(repeatedAnswer(['I am here.','What happened?'],['I am here!']),true)
  assert.equal(repeatedAnswer(['I am fine.'],null),false)
})
test('copy retry distinguishes a repeated value from a greeting or a repeated input',()=>{
  const prior={key:'first',sentences:['Maple!']}
  const reply={copiedFirst:true,sentences:['maple?']}
  assert.equal(repeatedCopy(reply,prior,'next'),true)
  assert.equal(repeatedCopy(reply,prior,'first'),false)
  assert.equal(repeatedCopy(reply,null,'next'),false)
  assert.equal(repeatedCopy({...reply,copiedFirst:false},prior,'next'),false)
  assert.equal(repeatedCopy({...reply,sentences:['Oak']},prior,'next'),false)
  assert.equal(repeatedCopy({...reply,sentences:['Maple syrup']},{...prior,sentences:['Maple syrup']},'next'),false)
})
