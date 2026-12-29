// Never lock the page to a fallback when the font arrives late.
;(() => {
 const reveal=()=>document.documentElement.classList.remove('preparing')
 const deadline=setTimeout(reveal,1900)
 const dom=new Promise(resolve=>document.addEventListener('DOMContentLoaded',resolve,{once:true}))
 const font=document.fonts?.load('500 16px Estedad','File').catch(()=>{})
 Promise.all([dom,font]).then(()=>{clearTimeout(deadline);reveal()})
})()
const $=s=>document.querySelector(s),all=s=>document.querySelectorAll(s)
function mode(v){document.body.classList.toggle('light',v);localStorage.light=+v}
mode(localStorage.light!=="0")
$('.mode').onclick=()=>mode(!+localStorage.light)
function toast(t){$('output').hidden=false;$('output').textContent=t;setTimeout(()=>$('output').hidden=true,2400)}
async function copy(t){try{await navigator.clipboard.writeText(t);toast('Link copied')}catch{prompt('Copy link',t)}}
all('time').forEach(t=>t.textContent=new Date(+t.textContent*1000).toLocaleString('en-US'))
function el(box,tag,t,fn){let b=document.createElement(tag);box.append(b);b.textContent=t;if(fn){b.type='button';b.onclick=fn}return b}
document.querySelectorAll('form[action="/logout"]').forEach(f=>f.onsubmit=()=>sessionStorage.removeItem('transfers'))
if($('#files')){
 window.onhashchange=()=>{
 let a=[...all('aside a[href^="#"]')].find(a=>a.hash===location.hash)||$('aside a[href^="#"]')
 all('section').forEach(s=>s.hidden='#'+s.id!==a.hash)
 all('aside a').forEach(b=>b.classList.toggle('active',b===a))
 $('#heading').textContent=a.querySelector('span').textContent
 all('aside a').forEach(link=>link.removeAttribute('aria-current'))
 a.setAttribute('aria-current','page')
 document.body.classList.remove('open')
 $('#menu').setAttribute('aria-expanded',String(innerWidth>850&&!document.body.classList.contains('compact')))
 window.scrollTo(0,0)
 }
 onhashchange()

 const menu=$('#menu')
 function drawer(toggle=false){
  const mobile=innerWidth<=850
  if(toggle)document.body.classList.toggle(mobile?'open':'compact')
  else document.body.classList.remove('open')
  const shown=mobile?document.body.classList.contains('open'):!document.body.classList.contains('compact')
  menu.setAttribute('aria-expanded',String(shown))
  if(toggle&&mobile&&shown)$('aside a.active').focus()
 }
 menu.onclick=()=>drawer(true)
 $('#veil').onclick=()=>drawer()
 matchMedia('(max-width:850px)').addEventListener('change',()=>drawer())
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.body.classList.contains('open')){drawer();menu.focus()}})
 all('aside a').forEach(a=>a.onclick=()=>drawer())
 function plot(){
 const n=+$('#period').value,box=$('#chart'),data=JSON.parse(box.dataset.stats)
 box.replaceChildren()
 const days=Array.from({length:n},(_,i)=>new Date(Date.now()-(n-1-i)*86400000))
 const rows=days.map(day=>data.find(d=>d[0]===day.toISOString().slice(0,10))||['',0,0])
 const max=Math.max(1,...rows.flatMap(r=>r.slice(1,3)))
 rows.forEach((r,i)=>{
 const col=el(box,'div',''),date=days[i].toLocaleDateString('en-US',{day:'numeric',month:'numeric',timeZone:'UTC'})
 for(let j of [1,2]){
 const bar=el(col,'progress','');bar.max=max;bar.value=r[j];bar.title=date+(j===1?' Uploads ':' Downloads ')+r[j]
 }
 el(col,'small',n===7||i%6===0?date:'')
 })
 }
 $('#period').onchange=plot;plot()
 all('[value=delete]').forEach(b=>b.onclick=()=>confirm('Permanently delete this file?'))
 all('[data-copy]').forEach(b=>b.onclick=()=>copy(location.origin+b.dataset.copy))
}

if($('#remaining')){
 const label=$('#remaining')
 function update(){
 const t=Math.max(0,Math.floor(label.dataset.end-Date.now()/1000))
 label.textContent=t?Math.floor(t/3600)+' hours and '+Math.floor(t/60)%60+' minutes and '+t%60+' seconds':'Expired'
 if(!t)$('.primary').disabled=true
 }
 update();setInterval(update,1000)
}

const gate = document.querySelector('#require-pass')
if (gate) {
 const form = gate.form
 const syncGate = () => {
  form.querySelector('#public-warning').hidden = gate.checked
  const confirm = form.elements.confirm_public
  confirm.required = !gate.checked
  confirm.disabled = gate.checked
  confirm.checked = false
  form.elements.mode.value = gate.checked ? 'locked' : 'open'
  form.querySelector('#access-fields').hidden = !gate.checked
  form.querySelectorAll('input[type=password]').forEach(field => {
   field.required = gate.checked
   field.disabled = !gate.checked
  })
 }
 gate.onchange = syncGate
 syncGate()
}
