document.addEventListener('DOMContentLoaded',()=>{
const q=s=>document.querySelector(s)
if(!q('#items'))return
const items=q('#items')
q('#reset').onclick=()=>{page=0;for(let id of ['#filter','#kind','#search'])q(id).value='';render()}
let page=0,visible=[]
function selection(){
 let n=visible.filter(r=>r.firstElementChild.checked).length
 q('#count').textContent=n+' selected'
 q('#batch').hidden=!n
 q('#every').checked=n>0&&n===visible.length
 q('#every').indeterminate=n>0&&n<visible.length
}
let revision=0,timer
function display(count){
 visible=[...items.querySelectorAll('.item')]
 visible.forEach(bind)
 q('#counter').textContent=count?'Page '+(page+1)+' · '+count+' File':'No matching files'
 q('#prev').disabled=!page;q('#next').disabled=(page+1)*10>=count
 q('#reset').hidden=count>0;selection()
}
function render(){
 q('#batch').hidden=true
 q('#every').disabled=true
 items.inert=true
 const id=++revision
 clearTimeout(timer)
 timer=setTimeout(async()=>{
  try{
   const params=new URLSearchParams({page})
   for(const key of ['sort','search','filter','kind'])params.set(key,q('#'+key).value)
   const res=await fetch('/admin/library?'+params)
   if(id!==revision)return
   if(res.status===403){location.href='/admin';return}
   if(!res.ok)throw Error()
   const result=await res.json()
   if(id!==revision)return
   items.innerHTML=result.html
   page=result.page
   items.querySelectorAll('time').forEach(t=>t.textContent=new Date(+t.textContent*1000).toLocaleString('en-US'))
   items.querySelectorAll('[data-copy]').forEach(b=>b.onclick=()=>copy(location.origin+b.dataset.copy))
   display(result.count)
  }catch{if(id===revision){selection();toast('Could not load files')}}
  finally{if(id===revision){q('#every').disabled=false;items.inert=false}}
 },120)
}
for(let id of ['#search','#filter','#sort'])q(id).oninput=()=>{page=0;render()}
q('#prev').onclick=()=>{page--;render()}
q('#next').onclick=()=>{page++;render()}
q('#every').onchange=e=>{visible.forEach(r=>r.firstElementChild.checked=e.target.checked);selection()}
q('#bulk').onsubmit=e=>{if(e.submitter.value==='erase'&&!confirm('Permanently delete selected files?'))e.preventDefault()}
function bind(r){
 r.firstElementChild.onchange=selection
 const modal=r.querySelector('dialog')
 r.querySelector('.openfile').onclick=()=>modal.showModal()
 r.querySelector('.edit').onclick=()=>modal.showModal()
 r.querySelector('.close').onclick=()=>modal.close()
}
q('#findevent').oninput=e=>document.querySelectorAll('#events p').forEach(p=>p.hidden=!p.textContent.includes(e.target.value))
display(Number(items.dataset.count))
})

document.addEventListener('DOMContentLoaded',()=>{const by=id=>document.getElementById(id)
 if(by('items')){
  const layout=()=>{
   let grid=localStorage.fileLayout==='grid'
   by('items').classList.toggle('tiles',grid)
   by('layout').textContent=grid?'List view':'Grid view'
  }
  by('layout').onclick=()=>{localStorage.fileLayout=localStorage.fileLayout==='grid'?'list':'grid';layout()}
  layout()
  by('copyselected').onclick=()=>copy([...document.querySelectorAll('[name=ids]:checked')].map(i=>location.origin+'/f/'+i.value).join('\n'))
  const labels=['Images','Audio and video','Archives','Documents','Other']
  const types=new Map(Object.entries(JSON.parse(by('items').dataset.types)))
  for(let [code,bytes] of types){
   const type=labels[code]
   el(by('kind'),'option',type).value=code
   const row=el(by('breakdown'),'div','');row.className='line'
   el(row,'b',type)
   const bar=el(row,'progress','');bar.max=Math.max(1,...types.values());bar.value=bytes
   el(row,'bdi',bytes.toLocaleString('en-US')+' bytes')
  }
  if(!types.size)by('breakdown').textContent='Nothing uploaded yet.'
  by('kind').onchange=()=>by('search').dispatchEvent(new Event('input'))
 }
})
