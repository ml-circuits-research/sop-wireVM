// One change relative to the wire prompt. This describes what a published
// result means. The decision, every argument and the STOP still come from the model.
export function receipts(client){
  return Object.freeze({...client,wire:input=>{
    const system=input.system.replace('A finding needs a report.',
      'A vm.result is already a reply. A dialog.finding from the same call is its evidence and cannot be reported again. Only a finding without a reply needs a report.')
    if(system===input.system)throw Error('Original prompt changed')
    return client.wire({...input,system})
  }})
}
