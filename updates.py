"""Version checks and a fixed, local handoff to a separately installed worker."""
import json
import os
import re
import time
import threading
import urllib.request
from pathlib import Path


VERSION='1.1.0'
REPO='MohmRzw/FileDrop'
TAG=re.compile(r'v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)')

def version(tag):
    match=TAG.fullmatch(tag)
    if not match: raise ValueError('Invalid tag')
    return tuple(map(int,match.groups()))

def catalog():
    req=urllib.request.Request('https://api.github.com/repos/'+REPO+'/releases?per_page=30',
                               headers={'User-Agent':'FileDrop-release-check'})
    with urllib.request.urlopen(req,timeout=10) as res:
        rows=json.loads(res.read(2**20))
    stable=[r for r in rows if not r['draft'] and not r['prerelease'] and TAG.fullmatch(r['tag_name'])]
    stable.sort(key=lambda x:version(x['tag_name']),reverse=True)
    if not stable: raise ValueError('No stable releases')
    return stable

def releases(current):
    stable=catalog()
    latest=stable[0]
    notes=[r['tag_name']+'\n'+(r.get('body') or '')[:3000] for r in stable if version(r['tag_name'])>version(current)]
    return dict(latest=latest['tag_name'],date=latest['published_at'],notes='\n\n'.join(notes) or (latest.get('body') or '')[:3000],
                checked=int(time.time()),available=bool(notes))

def read_cache(cache):
    try:
        data=json.loads(cache.read_text())
        if not isinstance(data,dict) or not isinstance(data.get('latest'),str): return {}
        version(data['latest'])
        if not isinstance(data.get('checked'),int) or not 0<data['checked']<=time.time(): return {}
        return {k:data[k] for k in ('latest','checked','notes','date') if k in data}
    except (OSError,ValueError): return {}

def install(a):
    from flask import abort, request, session
    from werkzeug.security import check_password_hash
    a.defaults.update(checkUpdates=1,checkHours=12,showUpdates=1)
    cache=a.root/'versions.json'
    state=read_cache(cache)
    current='v'+VERSION
    state.update(current=current,checking=False,available=False)
    if state.get('latest') and TAG.fullmatch(state['latest']):
        state['available']=version(state['latest'])>version(current)
    attempts=[]
    def run():
        try:
            result=releases(current)
            with a.lock:
                state.update(result,error=False)
                tmp=cache.with_suffix('.tmp')
                tmp.write_text(json.dumps(result))
                os.replace(tmp,cache)
        except Exception:
            state['error']=True
        finally:
            state['checking']=False

    @a.app.route('/admin/version',methods=['GET','POST'])
    def info():
        if not session.get('admin'):abort(403)
        now=time.time()
        with a.lock:
            job=a.root/'update-request.json'
            marker=Path('/run/filedrop-update/ready')
            ready=marker.is_file() and time.time()-marker.stat().st_mtime<180
            if request.method=='POST' and request.form.get('action')=='update':
                if state['checking'] or now-state.get('checked',0)>86400 or not ready or state.get('error') or not state.get('available') or job.exists():abort(409)
                if request.form.get('version')!=state['latest']:abort(409)
                attempts[:]=[x for x in attempts if now-x<300]
                if len(attempts)>=5:abort(429)
                attempts.append(now)
                if not check_password_hash((a.root/'admin').read_text(),request.form.get('password','')):abort(403)
                if a.config('otp') and not a.pyotp.TOTP(a.config('otp')).verify(request.form.get('code','')):abort(403)
                delay=request.form.get('delay',0,type=int)
                if delay not in (0,1,6,12,24):abort(400)
                tmp=job.with_suffix('.tmp')
                tmp.write_text(json.dumps(dict(tag=state['latest'],after=int(now+delay*3600))))
                os.replace(tmp,job)
                a.log('درخواست به‌روزرسانی')
            elif request.method=='POST' and request.form.get('action')=='cancel':
                job.unlink(missing_ok=True)
            elif not state['checking'] and now-state.get('attempt',0)>60 and (request.method=='POST' or
                 a.config('checkUpdates') and now-state.get('checked',0)>3600*a.config('checkHours')):
                state.update(checking=True,attempt=now)
                threading.Thread(target=run,daemon=True).start()
            try: progress=Path('/run/filedrop-update/status').read_text()[:200]
            except OSError: progress=''
            try: history=Path('/run/filedrop-update/history').read_text().splitlines()[-12:]
            except OSError: history=[]
            return dict(state,history=history,ready=ready,queued=job.exists(),progress=progress,show=a.config('showUpdates'))
