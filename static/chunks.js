async function uploadParts(file,opts,cfg,csrf,box,progress,label,cancel,size){
 const key='fd:'+JSON.stringify([file.name,file.size,file.lastModified])
 let state,stopped=false,paused=false,failed=false,done=0,last=performance.now(),lastDone=0,speed=0,start=last
 const sleep=ms=>new Promise(ok=>setTimeout(ok,ms))
 const pause=el(box,'button','توقف',()=>{paused=!paused;pause.textContent=paused?'ادامه':'توقف';if(paused)label.textContent='متوقف شد • قطعات در حال ارسال تکمیل می‌شوند'})
 const post=async(path,body,extra={})=>{
  for(let n=0;;n++){
   try{
    const r=await fetch(path,{method:'POST',headers:{'X-CSRF':csrf,'X-Resume':state?.token||'',...extra},body})
    if(!r.ok){const e=new Error('HTTP');e.status=r.status;if(r.status===413)e.max=(await r.json()).maximum;throw e}
    return await r.json()
   }catch(e){
    if(stopped||n>=cfg.retries||path.startsWith('/parts?')||e.status&&e.status<500&&e.status!==429)throw e
    label.textContent=navigator.onLine?'تلاش مجدد…':'اتصال قطع شد'
    await sleep(Math.min(8000,500*2**n))
   }
  }
 }
 const uri=()=>'/parts/'+state.id+'/'
 cancel.onclick=()=>{stopped=true;cancel.disabled=true;pause.disabled=true;label.textContent='در حال لغو…'}
 try{
  if(cfg.resume)try{state=JSON.parse(localStorage.getItem(key))}catch{}
  if(!/^[a-f0-9]{32}$/.test(state?.id))state=null
  if(state){
   try{
    const status=await post(uri()+'status')
    if(confirm('انتقال قبلی با تنظیمات قبلی ادامه پیدا کند؟'))Object.assign(state,status)
    else{await post(uri()+'cancel');state=null}
   }catch(e){if([404,410].includes(e.status))state=null;else throw e}
  }
  if(!state){
   state=await post('/parts?'+new URLSearchParams({...opts.params,name:file.name,size:file.size}),null,{'X-Password':encodeURIComponent(opts.password)})
   if(cfg.resume)try{localStorage.setItem(key,JSON.stringify(state))}catch{}
  }
  const known=new Map(state.parts)
  const part=i=>file.slice(i*state.unit,(i+1)*state.unit)
  const hash=async blob=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())),v=>v.toString(16).padStart(2,'0')).join('')
  for(const [i,digest] of known){
   if(stopped)break
   label.textContent='تطبیق با قطعات قبلی…'
   if(await hash(part(i))!==digest)throw Error('mismatch')
   done+=part(i).size
   progress.value=done/file.size
  }
  let index=0,offset=done;lastDone=done;start=last=performance.now()
  async function worker(){
   while(!failed&&!stopped){
    if(paused){await sleep(150);continue}
    const i=index++
    if(i*state.unit>=file.size)return
    if(known.has(i))continue
    const b=part(i)
    try{
     await post(uri()+i,b,{'X-Digest':await hash(b)})
     done+=b.size
     let now=performance.now(),avg=(done-offset)*1000/Math.max(1,now-start)
     if(now-last>500){speed=(done-lastDone)*1000/(now-last);last=now;lastDone=done}
     progress.value=done/file.size
     if(!paused)label.textContent=Math.floor(progress.value*100)+'٪ • '+size(done)+' / '+size(file.size)+(cfg.showSpeed?' • '+size(speed||avg)+'/s • میانگین '+size(avg)+'/s':'')+(cfg.showEta?' • '+Math.ceil((file.size-done)/avg)+' ثانیه':'')
    }catch(e){failed=e}
   }
  }
  await Promise.all(Array.from({length:cfg.parallel},worker))
  if(stopped){await post(uri()+'cancel');try{localStorage.removeItem(key)}catch{};throw Error('cancel')}
  if(failed)throw failed
  pause.disabled=cancel.disabled=true
  const result=await post(uri()+'finish')
  try{localStorage.removeItem(key)}catch{}
  return result
 }finally{pause.remove()}
}
