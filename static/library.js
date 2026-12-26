document.addEventListener('DOMContentLoaded',()=>{
const q=s=>document.querySelector(s)
if(!q('#items'))return
const rows=[...document.querySelectorAll('.item')]
q('#reset').onclick=()=>{for(let id of ['#filter','#kind','#search'])q(id).value='';render()}
let page=0,visible=[]
function selection(){
 let n=visible.filter(r=>r.firstElementChild.checked).length
 q('#count').textContent=n+' انتخاب شده'
 q('#batch').hidden=!n
 q('#every').checked=n>0&&n===visible.length
 q('#every').indeterminate=n>0&&n<visible.length
}
function render(){
 let f=q('#filter').value,k=q('#sort').value
 let found=rows.filter(r=>(!q('#kind').value||q('#kind').value===r.dataset.kind)&&r.querySelector('bdi').textContent.toLowerCase().includes(q('#search').value.trim().toLowerCase())&&(!f||r.dataset.state===f||r.dataset[f]==='1'))
 found.sort((a,b)=>(a.dataset[k]-b.dataset[k])*(k==='size'||k==='hits'?-1:1))
 visible=found.slice(page*10,page*10+10)
 rows.forEach(r=>{r.hidden=true;r.firstElementChild.checked=false})
 visible.forEach(r=>{r.hidden=false;q('#items').append(r)})
 q('#counter').textContent=found.length?'صفحه '+(page+1)+' · '+found.length+' فایل':'فایلی پیدا نشد'
 q('#prev').disabled=!page;q('#next').disabled=(page+1)*10>=found.length
 q('#reset').hidden=found.length>0;selection()
}
for(let id of ['#search','#filter','#sort'])q(id).oninput=()=>{page=0;render()}
q('#prev').onclick=()=>{page--;render()}
q('#next').onclick=()=>{page++;render()}
q('#every').onchange=e=>{visible.forEach(r=>r.firstElementChild.checked=e.target.checked);selection()}
q('#bulk').onsubmit=e=>{if(e.submitter.value==='erase'&&!confirm('فایل‌های انتخاب شده برای همیشه حذف شوند؟'))e.preventDefault()}
rows.forEach(r=>{
 r.firstElementChild.onchange=selection
 const modal=r.querySelector('dialog')
 r.querySelector('.openfile').onclick=()=>modal.showModal()
 r.querySelector('.edit').onclick=()=>modal.showModal()
 r.querySelector('.close').onclick=()=>modal.close()
})
q('#findevent').oninput=e=>document.querySelectorAll('#events p').forEach(p=>p.hidden=!p.textContent.includes(e.target.value))
render()
})

document.addEventListener('DOMContentLoaded',()=>{const by=id=>document.getElementById(id)
 if(by('items')){
  const layout=()=>{
   let grid=localStorage.fileLayout==='grid'
   by('items').classList.toggle('tiles',grid)
   by('layout').textContent=grid?'نمای فهرستی':'نمای شبکه‌ای'
  }
  by('layout').onclick=()=>{localStorage.fileLayout=localStorage.fileLayout==='grid'?'list':'grid';layout()}
  layout()
  by('copyselected').onclick=()=>copy([...document.querySelectorAll('[name=ids]:checked')].map(i=>location.origin+'/f/'+i.value).join('\n'))
  const rows=[...document.querySelectorAll('.item')]
  const types=new Map()
  for(let r of rows){
   let ext=r.querySelector('bdi').textContent.split('.').pop().toLowerCase()
   let type=/^(jpeg|jpg|webp|png|gif|svg|avif)$/.test(ext)?'تصویر':/^(mp4|webm|mov|mp3|wav|mkv)$/.test(ext)?'صوت و ویدئو':/^(zip|rar|7z|gz)$/.test(ext)?'فشرده':/^(txt|pdf|docx?|xlsx?|md|csv)$/.test(ext)?'سند':'سایر'
   r.dataset.kind=type
   types.set(type,(types.get(type)||0)+Number(r.dataset.size))
  }
  for(let [type,bytes] of types){
   el(by('kind'),'option',type).value=type
   const row=el(by('breakdown'),'div','');row.className='line'
   el(row,'b',type)
   const bar=el(row,'progress','');bar.max=Math.max(1,...types.values());bar.value=bytes
   el(row,'bdi',bytes.toLocaleString('fa-IR')+' بایت')
  }
  if(!rows.length)by('breakdown').textContent='هنوز فایلی ثبت نشده.'
  by('kind').onchange=()=>by('search').dispatchEvent(new Event('input'))
 }
})
