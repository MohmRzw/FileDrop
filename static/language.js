document.getElementById('language').onclick=e=>{
 const fa=document.documentElement.lang==='fa'
 document.cookie=e.currentTarget.dataset.cookie+'='+(fa?'en':'fa')+'; Max-Age=31536000; Path=/; SameSite=Lax'+(location.protocol==='https:'?'; Secure':'')
 if(window.hasDraft?.())return toast(fa?'زبان در بازدید بعدی تغییر می‌کند':'Language will change on your next visit')
 location.reload()
}
