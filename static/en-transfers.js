if(document.querySelector('#transfer-settings')){
 const f=document.querySelector('#transfer-settings'),field=k=>f.elements.namedItem(k),fmt=x=>Math.floor(x).toLocaleString('en-US'),space=document.querySelector('#space'),list=document.querySelector('#active-list')
 let capacity,max=0,unit=field('unit')
 const tr=(tag,cls,parent,label='')=>{
  const node=document.createElement(tag)
  node.className=cls;node.textContent=label;parent.append(node);return node
 }
 const action=(parent,label,fn)=>{
  const b=tr('button','',parent,label);b.type='button';b.onclick=fn;return b
 }
 const card=tr('div','allocation',f)
 field('fullDisk').closest('label').before(card)
 const head=tr('div','alloc-head',card)
 const amount=tr('strong','',head)
 tr('span','',head,'Available after changes')
 const track=tr('div','alloc-track',card)
 const legends=tr('div','alloc-legend',card)
 const items=['Other usage','Stored files','Temporary data','Pending','System reserve','Free'].map(label=>{
  const bar=tr('span','',track)
  const row=tr('div','',legends,label)
  return {label,bar,value:tr('bdi','',row)}
 })
 const human=x=>x>=2**30?(x/2**30).toFixed(2)+' GiB':fmt(x/2**20)+' MiB'
 function chart(c,guard,max){
  amount.textContent=human((field('limit').readOnly?max:Math.min(max,field('limit').value*mib()))*2**20)
  let left=c.volume
  const used=c.volume-c.free
  const parts=[used-c.used-c.written,c.used,c.written,c.reserved-c.written,guard,c.free-guard-c.reserved+c.written]
  items.forEach(({bar,label,value},i)=>{
   const n=Math.min(left,Math.max(0,parts[i]));left-=n
   value.textContent=human(n)
   bar.style.flexGrow=n/c.volume*100
   bar.title=label+' · '+human(n)+' · '+(100*n/c.volume).toFixed(1)+'%'
   bar.setAttribute('aria-label',bar.title)
  })
 }
 const sliders={}
 const mib=()=>({MB:1,GB:1024,TB:1048576})[unit.value]
 for(const key of ['percent','quota','limit','reserve']){
  const x=field(key),label=x.closest('label')
  const box=tr('div','slider-box',label.parentElement)
  label.after(box);box.append(label)
  const track=tr('input','fd-range',box)
  track.type='range';track.setAttribute('aria-label',label.firstChild.textContent)
  const picks=tr('div','choices',box)
  const readout=tr('bdi','readout',box)
  const set=v=>{
   if(key==='limit')unit.value='MB'
   x.value=v;x.dispatchEvent(new Event('input',{bubbles:true}))
  }
  const quick=key==='limit'?[100,256,512,1024,2048,5120,10240,20480,51200,102400,1048576]:key==='percent'?[25,50,75,90,100]:[]
  const buttons=quick.map(n=>action(picks,key==='percent'?n+'%':n<1024?n+' MB':n===1048576?'1 TB':n/1024+' GB',()=>set(n)))
  track.oninput=()=>{
   const n=key==='limit'?Math.round(Math.pow(Math.max(max,1),+track.value/1000)):+track.value
   set(Math.min(n,key==='limit'?max:+track.max))
  }
  sliders[key]=ceiling=>{
   box.hidden=x.readOnly
   track.min=key==='reserve'||key==='limit'?0:1
   track.max=key==='limit'?1000:Math.max(+track.min,ceiling)
   track.disabled=ceiling<1
   track.value=key==='limit'?Math.log(Math.max(1,x.value*mib()))/Math.log(Math.max(max,2))*1000:x.value
   track.setAttribute('aria-valuetext',x.value+' '+(key==='percent'?'%':key==='limit'?unit.value:'GB'))
   readout.textContent=track.getAttribute('aria-valuetext')
   track.title=readout.textContent
   buttons.forEach((b,i)=>{b.disabled=quick[i]>ceiling;b.setAttribute('aria-pressed',quick[i]===x.value*(key==='limit'?mib():1))})
  }
 }
 const profiles=tr('div','profiles',f)
 f.querySelector('details').before(profiles)
 tr('strong','',profiles,'Transfer performance')
 const keys=['chunk','parallel','simultaneous','retries']
 const presets=[['Eco',2,1,1,2],['Balanced',8,2,2,3],['Performance',16,3,2,4]]
 const modes=presets.map(([title,...vals])=>{
  const b=action(profiles,title,()=>{
   keys.forEach((k,i)=>field(k).value=vals[i]);field('chunk').dispatchEvent(new Event('input',{bubbles:true}))
  })
  tr('small','',b,vals[0]+' MB · '+vals[1]+' × '+vals[2])
  return b
 })
 const adv=f.querySelector('details')
 const custom=action(profiles,'Custom',()=>{adv.open=true;field('chunk').focus()})
 const save=tr('div','save-bar',f)
 const original=new FormData(f)
 save.append(f.querySelector('.primary'))
 const undo=action(save,'Discard changes',()=>{
  for(const [k,v] of original)if(field(k))field(k).value=v
  dirty=false;calculate()
 })
 let dirty=false
 addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}})
 function calculate(){
  dirty=Array.from(original).some(([k,v])=>field(k)&&field(k).value!==v)
  undo.hidden=!dirty;save.classList.toggle('pending',dirty)
  const chosen=presets.findIndex(row=>keys.every((k,i)=>+field(k).value===row[i+1]))
  modes.forEach((b,i)=>b.setAttribute('aria-pressed',chosen===i))
  custom.setAttribute('aria-pressed',chosen===-1)

  document.querySelector('#presets').replaceChildren(...(unit.value==='MB'?[100,256,512]:[1,2,5,10,20,50,100]).map(x=>new Option(x,x)))
  if(!capacity)return
  const c=capacity,g=2**30,m=2**20,mode=+field('fullDisk').value,
   quota=mode===1?Infinity:(mode===2?Math.floor(c.volume*field('percent').value/100):field('quota').value*g)-c.used-c.reserved,
   guard=+field('smart').value?c.autoGuard:Math.max(c.floor,field('reserve').value*g),disk=c.free-guard-c.reserved+c.written
  field('percent').readOnly=mode!==2
  field('reserve').readOnly=!!+field('smart').value
  field('quota').readOnly=!!+field('fullDisk').value
  field('limit').readOnly=!!+field('fullFile').value
  unit.disabled=field('limit').readOnly
  if(unit.disabled){field('limit').value=field('limit').defaultValue;unit.value='MB'}
  max=Math.max(0,Math.floor(Math.min(quota,disk)/m))
  chart(c,guard,max)
  amount.title=field('limit').readOnly?human(max*m):human(Math.min(max,field('limit').value*mib())*m)
  sliders.percent(100);sliders.limit(max)
  sliders.reserve(Math.min(1000,Math.floor((c.free-c.reserved+c.written)/g)))
  sliders.quota(Math.floor((c.used+c.free+c.written-guard)/g))
  const pct=Math.round(100*(1-c.free/c.volume))
  document.querySelector('#disk-meter').value=pct
  document.querySelector('#disk-detail').textContent=fmt(pct)+'% · '+fmt((c.volume-c.free)/m)+' / '+fmt(c.volume/m)+' MiB · FileDrop '+fmt(c.used/m)+' MiB'
  space.textContent='Free space '+fmt(c.free/m)+' MB • System reserve '+fmt(guard/m)+' MB • Pending '+fmt((c.reserved-c.written)/m)+' MB • Current maximum '+fmt(max)+' MB ('+(max/1024).toFixed(3)+' GB) • Limited by '+(disk<quota?'Disk':'Quota')
  space.classList.toggle('warn',!field('limit').readOnly&&field('limit').value*(unit.value==='TB'?1048576:unit.value==='GB'?1024:1)>max)
 }
 async function refresh(id){
  try{
   const res=await fetch('/admin/transfers',id?{method:'POST',body:new URLSearchParams({csrf:field('csrf').value,id})}:{})
   if(!res.ok)throw Error()
   let data=await res.json();capacity=data.capacity;calculate()
   list.replaceChildren()
   el(list,'p','Verified temporary data '+fmt(capacity.written/1048576)+' MB')
   if(!data.rows.length)el(list,'p','No active transfers.')
   for(let [key,name,size,start,last,done,active] of data.rows){
    let item=el(list,'article','');el(item,'bdi',name)
    el(item,'progress','').value=done/size
    el(item,'p',(active?'Uploading':'Incomplete')+' • '+fmt(100*done/size)+'% • '+fmt(done/1048576)+' / '+fmt(size/1048576)+' MB • Started '+new Date(start*1000).toLocaleString('en-US')+' • Last activity '+new Date(last*1000).toLocaleString('en-US')+' • Average '+fmt(done/1024/Math.max(1,last-start))+' KB/s')
    el(item,'button','Cancel transfer',()=>{if(confirm('Delete this transfer?'))refresh(key)})
   }
  }catch{toast('Transfer busy or session ended; Please try again.')}
 }
 f.oninput=e=>{if(e.target.type!=='range')calculate()}
 document.querySelector('#usemax').onclick=()=>{if(max){field('fullFile').value='0';unit.value='MB';field('limit').value=max;calculate()}}
 document.querySelector('#transferReset').onclick=()=>{for(let x of f.querySelectorAll('[data-default]'))x.value=x.dataset.default;unit.value='MB';field('limit').value=512;field('reserve').value=1;calculate()}
 f.onsubmit=async e=>{
  e.preventDefault()
  const submit=save.querySelector('.primary')
  if(submit.disabled)return
  submit.disabled=true

  try{
   const submitted=new FormData(f)
   let body=new FormData(f);if(field('limit').readOnly)body.set('limit',String(field('limit').defaultValue));body.set('action','settings')
   const res=await fetch('/manage',{method:'POST',body})
   if(res.status===422){let data=await res.json();capacity=data.capacity;calculate();toast(data.message);return}
   if(!res.ok||!res.url.includes('/admin'))throw Error()
   if(!field('limit').readOnly)field('limit').defaultValue=String(Number(field('limit').value)*(unit.value==='TB'?1048576:unit.value==='GB'?1024:1))
   for(const [k,v] of submitted)original.set(k,v)
   if(!submitted.has('unit'))original.set('unit','MB')
   dirty=false;calculate();toast('Settings saved');refresh()
  }catch{toast('Could not save settings. Check your inputs and session.')}finally{submit.disabled=false}
 }
 document.querySelector('#purge').onclick=()=>{if(confirm('Delete expired transfers?'))refresh('stale')}
 refresh();addEventListener('hashchange',()=>refresh())
 setInterval(()=>{if(!document.hidden&&['#transfers','#settings','#storage'].includes(location.hash))refresh()},5000)
}
if(document.querySelector('#fd-version')){
 const btn=document.querySelector('#fd-version'),dialog=document.querySelector('#release'),upgrade=document.querySelector('#upgrade'),cancel=document.querySelector('#cancel-update'),status=document.querySelector('#release-state')
 let timer,version
 async function check(body){
  clearTimeout(timer)
  try{
   const res=await fetch('/admin/version',body?{method:'POST',body}:{})
   if(res.status===403&&!body){location.href='/admin';return}
   if(!res.ok)throw Error(res.status===403?'Check your credentials.':'Request failed.')
   const d=await res.json()
   version=d.latest
   document.querySelector('#update-history').textContent=d.history.join('\n')||'—'
   btn.textContent='FileDrop '+d.current+(d.available&&d.show?'  ↑ Update':d.error?'  ·':d.latest===d.current?'  ✓':'')
   btn.classList.toggle('new-version',!!(d.available&&d.show))
   document.querySelector('#version-info').textContent='Installed '+d.current+' • Stable '+(d.latest||'—')+(d.date?' • Released '+new Date(d.date).toLocaleDateString('en-US'):'')+(d.checked?' • Last checked '+new Date(d.checked*1000).toLocaleString('en-US'):'')
   status.textContent=d.checking?'Checking…':d.queued?'Queued • '+d.progress:d.error?'Could not reach GitHub ':d.progress||(d.available&&!d.ready?'Secure update service unavailable.':'')
   document.querySelector('#notes').textContent=d.notes||'—'
   upgrade.hidden=d.checking||!d.available||!d.ready||d.queued||d.error
   cancel.hidden=!d.queued
   timer=setTimeout(()=>check(),d.checking||d.queued||dialog.open?3000:300000)
  }catch(e){status.textContent=e.message;timer=setTimeout(()=>check(),15000)}
 }
 function action(name){return new URLSearchParams({csrf:upgrade.elements.csrf.value,action:name})}
 btn.onclick=()=>{dialog.showModal();check()}
 document.querySelector('#check-now').onclick=()=>check(action('check'))
 cancel.onclick=()=>check(action('cancel'))
 upgrade.onsubmit=e=>{e.preventDefault();if(confirm('Version '+version+' Install?')){const data=new FormData(upgrade);data.set('action','update');data.set('version',version);upgrade.reset();check(data)}}
 check()
}
