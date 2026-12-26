function initSend(){
const form=$('#send'),out=$('#result'),queue=$('#queue'),drop=$('#drop'),prefs=$('#prefs')
document.body.append($('#history'))
let files=[],text=false,busy=false
const size=n=>new Intl.NumberFormat('fa-IR',{maximumFractionDigits:2}).format(n<1048576?n/1024:n/1048576)+(n<1048576?' کیلوبایت':' مگابایت')
function settings(){
 $('#expire').textContent='حذف پس از '+$('#hours').selectedOptions[0].text
 $('#access').textContent=[$('#pw').value?'رمزدار':'',+$('#cap').value?$('#cap').value+' دانلود':'',$('#note').value?'توضیح':''].filter(Boolean).join(' · ')||'رمز و محدودیت دانلود'
}
for(const id of ['#expire','#access'])$(id).onclick=()=>prefs.showModal()
$('#closeprefs').onclick=$('#apply').onclick=()=>{if($('#cap').reportValidity())prefs.close()}
prefs.onclose=settings
$('#once').onchange=e=>{$('#cap').value=e.target.checked?1:0;$('#cap').readOnly=e.target.checked}
settings()
function draw(){
 $('#compose').hidden=!text;drop.hidden=text||files.length>0;queue.hidden=text||!files.length
 $('#filetab').setAttribute('aria-pressed',!text);$('#texttab').setAttribute('aria-pressed',text)
 $('#submit').hidden=!text&&!files.length
 queue.querySelectorAll('img').forEach(i=>URL.revokeObjectURL(i.src))
 queue.replaceChildren()
 if(!files.length)return
 const top=el(queue,'div','');top.className='line'
 el(top,'strong',files.length+' فایل · '+size(files.reduce((n,f)=>n+f.size,0)))
 el(top,'button','افزودن فایل',pick)
 el(top,'button','پاک کردن',()=>{files=[];draw()})
 files.forEach((f,i)=>{
 const row=el(queue,'div','');row.className='line'
 if(/^image\/(png|jpeg|webp)$/.test(f.type)){let img=el(row,'img','');img.src=URL.createObjectURL(f);img.width=48}
 el(row,'bdi',f.name);el(row,'small',size(f.size));el(row,'button','حذف',()=>{files.splice(i,1);draw()})
 })
}
function pick(){$('#file').click()}
$('#pick').onclick=pick
drop.onclick=e=>{if(!e.target.closest('button,input'))pick()}
$('#filetab').onclick=()=>{text=false;draw()}
$('#texttab').onclick=()=>{text=true;draw();$('#message').focus()}
function add(list){if(!busy&&list.length){form.hidden=false;text=false;files.push(...list);draw()}}
$('#file').onchange=e=>{add(e.target.files);e.target.value=''}
document.onpaste=e=>{if(!e.target.closest('input,textarea,dialog'))add(e.clipboardData.files)}
document.ondragover=e=>{e.preventDefault();if(!busy)form.classList.add('over')}
document.ondragleave=e=>{if(!e.relatedTarget)form.classList.remove('over')}
document.ondrop=e=>{e.preventDefault();form.classList.remove('over');if(!$('dialog[open]'))add(e.dataTransfer.files)}
const recent=()=>JSON.parse(sessionStorage.transfers||'[]')
$('#recent').onclick=()=>{
 const list=$('#list');list.replaceChildren()
 for(let {name,path} of recent()){
 if(!/^\/f\/[\w-]+$/.test(path))continue
 const row=el(list,'div','');row.className='line'
 el(row,'bdi',name);el(row,'a','مشاهده').href=path;el(row,'button','کپی',()=>copy(location.origin+path))
 }
 if(!list.children.length)list.textContent='هنوز چیزی ارسال نکردید.'
 $('#history').showModal()
}
$('#clear').onclick=()=>{sessionStorage.removeItem('transfers');$('#history').close()}
$('#dismiss').onclick=()=>$('#history').close()
function transfer(box,f,opts){
 return new Promise(done=>{
 box.replaceChildren()
 el(box,'bdi',f.name)
 const x=new XMLHttpRequest(),start=Date.now(),p=el(box,'progress',''),label=el(box,'small','در حال ارسال…'),cancel=el(box,'button','لغو',()=>x.abort())
 x.open('POST','/upload?'+new URLSearchParams({...opts.params,name:f.name}))
 x.setRequestHeader('X-CSRF',form.dataset.token);x.setRequestHeader('X-Password',encodeURIComponent(opts.password))
 x.upload.onprogress=e=>{p.value=e.loaded/f.size;const speed=e.loaded*1000/Math.max(1,Date.now()-start);label.textContent=Math.round(p.value*100)+'% · '+size(speed)+' در ثانیه · '+Math.ceil((f.size-e.loaded)/speed)+' ثانیه'}
 x.onloadend=()=>{
 p.remove();label.remove();cancel.remove()
 if(x.status!==200){
 el(box,'p',x.status===413?'حجم فایل یا فضای مصرفی بیش از حد مجاز است.':x.status===400?'نام، حجم یا پسوند فایل مجاز نیست.':'ارسال کامل نشد.')
 el(box,'button','تلاش مجدد',()=>transfer(box,f,opts));done();return
 }
 const res=JSON.parse(x.responseText),url=location.origin+res.share
 box.dataset.url=url
 try{sessionStorage.transfers=JSON.stringify([{name:f.name,path:res.share},...recent()].slice(0,20))}catch{}
 const plane=el(box,'img','');plane.src='/static/mark.svg';plane.alt='';plane.className='fly'
 el(box,'strong','لینک آماده است')
 const input=el(box,'input','');input.readOnly=true;input.dir='ltr';input.value=location.origin+res.link
 el(box,'button','کپی مستقیم',()=>copy(input.value));el(box,'button','کپی صفحه',()=>copy(url))
 el(box,'a','مشاهده').href=url
 const qr=el(box,'img','');qr.src=res.share.replace('/f/','/qr/');qr.width=124;qr.alt='QR'
 el(box,'a','ذخیره QR').href=qr.src;box.lastChild.download='filedrop.svg'
 if(navigator.share)el(box,'button','اشتراک',()=>navigator.share({url}).catch(()=>{}))
 el(box,'a','تلگرام').href='https://t.me/share/url?url='+encodeURIComponent(url)
 el(box,'a','واتساپ').href='https://wa.me/?text='+encodeURIComponent(url)
 done()}
 x.send(f)
 })
}
form.onsubmit=async e=>{
 e.preventDefault()
 if(prefs.open){prefs.close();return}
 if(busy)return
 if(text&&!$('#message').value.trim())return toast('متن را وارد کنید')
 if(!text&&!files.length)return pick()
 const batch=text?[new File([$('#message').value],'Note-'+Date.now()+'.txt')]:files
 if(!text)files=[]
 const opts={params:{hours:$('#hours').value,cap:$('#cap').value||0,note:$('#note').value},password:$('#pw').value}
 busy=true;form.hidden=true;out.hidden=false
 if(!out.children.length){
 el(out,'button','کپی همه لینک‌ها',()=>copy([...all('[data-url]')].map(d=>d.dataset.url).join('\n')))
 }
 for(const f of batch)await transfer(el(out,'div',''),f,opts)
 busy=false
 el(out,'button','ارسال بعدی',()=>{form.hidden=false;$('#message').value='';$('#pw').value='';settings();draw();form.scrollIntoView()})
}
draw()
}
if($('#send'))initSend()
