// Render once the local font and initial labels are ready. CSS also recovers without JS.
;(() => {
 const root=document.documentElement
 function show(fallback){
  if(!root.classList.contains('preparing'))return
  root.classList.toggle('system-font',fallback)
  root.classList.remove('preparing')
 }
 const remaining=Math.max(0,1700-(performance.now()-(performance.getEntriesByType('navigation')[0]?.responseStart||0)))
 const deadline=setTimeout(()=>show(true),remaining)
 const ready=new Promise(resolve=>document.addEventListener('DOMContentLoaded',resolve,{once:true}))
 Promise.all([ready,document.fonts.load('15px Estedad','فایل')]).then(([,fonts])=>{
  clearTimeout(deadline)
  show(!fonts.length)
 },()=>show(true))
})()
const $=s=>document.querySelector(s),all=s=>document.querySelectorAll(s)
function mode(v){document.body.classList.toggle('light',v);localStorage.light=+v}
mode(localStorage.light!=="0")
$('.mode').onclick=()=>mode(!+localStorage.light)
function toast(t){$('output').hidden=false;$('output').textContent=t;setTimeout(()=>$('output').hidden=true,2400)}
async function copy(t){try{await navigator.clipboard.writeText(t);toast('لینک کپی شد')}catch{prompt('کپی لینک',t)}}
all('time').forEach(t=>t.textContent=new Date(+t.textContent*1000).toLocaleString('fa-IR'))
function el(box,tag,t,fn){let b=document.createElement(tag);box.append(b);b.textContent=t;if(fn){b.type='button';b.onclick=fn}return b}
document.querySelectorAll('form[action="/logout"]').forEach(f=>f.onsubmit=()=>sessionStorage.removeItem('transfers'))
if($('#files')){
 window.onhashchange=()=>{
 let a=[...all('aside a[href^="#"]')].find(a=>a.hash===location.hash)||$('aside a[href^="#"]')
 all('section').forEach(s=>s.hidden='#'+s.id!==a.hash)
 all('aside a').forEach(b=>b.classList.toggle('active',b===a))
 $('#heading').textContent=a.textContent;document.body.classList.remove('open')
 window.scrollTo(0,0)
 }
 onhashchange()

 const menu=$('#menu')
 menu.onclick=()=>document.body.classList.toggle(innerWidth<=850?'open':'compact')
 document.addEventListener('keydown',e=>{if(e.key==='Escape')document.body.classList.remove('open')})
 all('aside a').forEach(a=>a.onclick=()=>document.body.classList.remove('open'))
 function plot(){
 const n=+$('#period').value,box=$('#chart'),data=JSON.parse(box.dataset.stats)
 box.replaceChildren()
 const days=Array.from({length:n},(_,i)=>new Date(Date.now()-(n-1-i)*86400000))
 const rows=days.map(day=>data.find(d=>d[0]===day.toISOString().slice(0,10))||['',0,0])
 const max=Math.max(1,...rows.flatMap(r=>r.slice(1,3)))
 rows.forEach((r,i)=>{
 const col=el(box,'div',''),date=days[i].toLocaleDateString('fa-IR',{day:'numeric',month:'numeric',timeZone:'UTC'})
 for(let j of [1,2]){
 const bar=el(col,'progress','');bar.max=max;bar.value=r[j];bar.title=date+(j===1?' آپلود ':' دانلود ')+r[j]
 }
 el(col,'small',n===7||i%6===0?date:'')
 })
 }
 $('#period').onchange=plot;plot()
 all('[value=delete]').forEach(b=>b.onclick=()=>confirm('فایل برای همیشه حذف شود؟'))
 all('[data-copy]').forEach(b=>b.onclick=()=>copy(location.origin+b.dataset.copy))
}

if($('#remaining')){
 const label=$('#remaining')
 function update(){
 const t=Math.max(0,Math.floor(label.dataset.end-Date.now()/1000))
 label.textContent=t?Math.floor(t/3600)+' ساعت و '+Math.floor(t/60)%60+' دقیقه و '+t%60+' ثانیه':'منقضی شد'
 if(!t)$('.primary').disabled=true
 }
 update();setInterval(update,1000)
}

const gate = document.querySelector('#require-pass')
if (gate) {
 const form = gate.form
 const syncGate = () => {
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
