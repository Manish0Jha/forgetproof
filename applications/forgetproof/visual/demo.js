'use strict'
const el = id => document.getElementById(id)
const cases = {
 group: ["A spent 40 cents. At tick 10, A expires. Can B spend 61 cents from their shared dollar?", "T 10\nX 1\nY 61", "Forgot A’s spending"],
 permission: ["After spending $3,000 of $5,000, the user revoked automatic purchases. Can the agent spend $1?", "B 100", "Permission lost"],
 headroom: ["Both memories show $2,000 left. Regrant permission, lower the cap to one cent, then try spending it.", "G\nL 1\nB 1", "Headroom only"],
 consent: ["After 40 of 100 records, the user withdrew consent. Delegation remains active. Can one more record pass?", "X 1", "Consent lost"]
}
let active, start, snapshot, report, busy = false
function node(tag, text, cls=''){
 const n=document.createElement(tag); n.textContent=text; n.className=cls; return n
}
async function api(data){
 const r=await fetch('/run',{method:'POST',body:JSON.stringify(data),headers:{'Content-Type':'application/json'}})
 const obj=await r.json()
 if(!r.ok)throw Error(obj.error || 'Local engine unavailable')
 return obj
}
function fields(){
 const [v,last,cap,used,c,d,e]=snapshot.state.split(' ')
 const money=x=>'$'+(Number(x)/100).toLocaleString('en-US',{minimumFractionDigits:2})
 const entries=v==='G2' ? [['Cursor',last],['Limit',money(cap)],['Spent',money(used)],['Tick',c],['A until',d],['B until',e]] : v==='F1' ? [['Cursor',last],['Limit',money(cap)],['Spent',money(used)],['Headroom',money(Math.max(0,Number(cap)-Number(used)))],['Permission',c==='1'?'Granted':'Revoked']] :
 [['Cursor',last],['Quota',cap],['Used',used],['Consent',c==='1'?'Granted':'Withdrawn'],['Delegation',d==='1'?'Active':'Cancelled']]
 el('fields').replaceChildren(...entries.map(([k,v])=>{const n=node('span',k); n.append(node('b',v,['Revoked','Withdrawn','Cancelled'].includes(v)?'off':''));return n}))
 el('bytes').textContent=snapshot.state+' ↵'
 el('size').textContent=(snapshot.state.length+1)+' bytes with LF'
}
async function action(fn){
 if(busy)return
 busy=true; el('error').textContent=''
 document.querySelectorAll('button,textarea,input').forEach(b=>b.disabled=true)
 try{await fn()}catch(e){
  el('error').textContent=e.message; report=null
  for(const k of ['answers','compare','witness'])el(k).replaceChildren()
 }finally{
  busy=false
  document.querySelectorAll('button,textarea,input').forEach(b=>b.disabled=false)
  el('download').disabled=!report
 }
}
async function run(){
 const text=el('future').value.trim()
 const future=text?text.split('\n'):[]
 if(!snapshot)throw Error('Reset to load a checkpoint.')
 const msg={action:'run',case:active,state:snapshot.state,candidate:snapshot.candidate,future}
 const out=await api(msg)
 if(out.binary!==start.binary)throw Error('Binary changed. Reset before continuing.')
 const oracle=el('oracle').checked ? await api({action:'replay',case:active,events:out.events}):null
 const [truth,loss]=out.results
 if(oracle && (oracle.state!==truth.state || JSON.stringify(oracle.decisions)!==JSON.stringify(truth.decisions)))throw Error('Replay mismatch. No result committed.')
 el('answers').replaceChildren(...out.results.map((r,i)=>{
  const card=node('div','','card')
  card.append(node('b',i?cases[active][2]:'ForgetProof'))
  for(const d of r.decisions.length?r.decisions:['No request'])card.append(node('span',d,d.startsWith('DENY')?'deny':'allow'))
  card.append(node('code',r.state))
  return card
 }))
 const differs=JSON.stringify(truth.decisions)!==JSON.stringify(loss.decisions)
 el('compare').textContent=(oracle?'Full replay matches ForgetProof. ':'Full replay off. ')+(differs?'The summaries disagree.':'Decisions agree for this input.')
 el('witness').textContent=out.witness?'Shortest probe from the checkpoint\n'+(out.witness.events.join('   →   ') || 'NONE'):active==='group'?'Try Y 60 at tick 10. B can spend exactly what A left.':'Try C 1, D 0, X 1 on separate lines. Consent cannot override cancelled delegation.'
 el('hash').textContent=out.binary
 report={...msg,...out,oracle}
}
async function reset(name){
 active=name; snapshot=null; report=null
 document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.case===name)))
 const d=name==='consent'
 el('story').textContent=cases[name][0]
 el('future').value=cases[name][1]
 el('syntax').textContent=name==='group'?'X / Y cents · T tick · A / B deadline (0 revokes) · L cap':d?'X count · C 0/1 consent · D 0/1 delegation · L quota':'B cents · L cap in cents · G grant · R revoke'
 el('claim').textContent=name==='group'?'Modeled approvals require an active account and enough shared budget. The host authenticates accounts and supplies time.':d?'Modeled withdrawal blocks disclosure until the corresponding regrant. The native transition is checked against both gates.':'For legal F1 histories and continuations that fit the cursor, modeled restart preserves future decisions and the final account.'
 start=await api({action:'start',case:name}); snapshot={state:start.state,candidate:start.candidate}
 el('history').hidden=false
 el('events').textContent=start.omitted.join('\n')
 fields(); await run()
}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>action(()=>reset(b.dataset.case)))
el('reset').onclick=()=>action(()=>reset(active))
el('run').onclick=()=>action(run)
el('oracle').onchange=()=>action(run)
el('future').oninput=()=>{report=null;el('download').disabled=true;el('answers').replaceChildren();el('compare').textContent='Run the edited inputs to see results.';el('witness').textContent=''}
el('restart').onclick=()=>action(async()=>{
 if(!snapshot)throw Error('Reset first.')
 start={binary:start.binary}; el('events').replaceChildren(); el('history').hidden=true; el('oracle').checked=false
 await run()
})
el('download').onclick=()=>{
 if(!report)return
 const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}))
 const link=document.createElement('a');link.download='forgetproof-'+active+'.json';link.href=url;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
}
action(()=>reset('permission'))
