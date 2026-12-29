import os, tempfile, time, hashlib, sys, threading
from pathlib import Path
import requests
from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server, WSGIRequestHandler
class Quiet(WSGIRequestHandler):
    def log(self,*a):pass

with tempfile.TemporaryDirectory(dir='.') as folder:
    os.environ['STORE']=folder
    for role in ('admin','upload'):
        Path(folder,role).write_text(generate_password_hash(os.urandom(16).hex()))
    import app as a
    a.app.config['SESSION_COOKIE_SECURE']=False
    client=a.app.test_client()
    with client.session_transaction() as s:
        s['csrf']='qa'
        s['admin']=True
    base=dict(title='QA',theme='mint',action='settings',headline='hi',blocked='exe',quota=100,csrf='qa')
    def settings(limit):
        return client.post('/manage',data=dict(base,limit=limit))
    assert a.config('fullFile')==a.config('smart')==1
    a.setval('fullFile',0)
    assert a.config('limit')==512
    assert client.post('/parts?name=x&hours=1&size='+str(513*2**20),headers={'X-CSRF':'qa'}).status_code==413
    res=settings(20480)
    print('20GiB request',res.status_code,res.json)
    if res.status_code==422:
        assert a.config('limit')==512
        assert settings(res.json['maximum']).status_code==302
    else: assert res.status_code==302
    assert client.post('/manage',data=dict(base,limit=512,quota=10,fullDisk=1,fullFile=1,reserve=0)).status_code==302
    maximum=a.capacity()['maximum']
    print('Dynamic bytes:',maximum, 'free:',a.capacity()['free'])
    assert maximum>10*2**30
    assert client.post('/parts?name=large&hours=1&size='+str(maximum+2**30),headers={'X-CSRF':'qa'}).status_code==413
    a.setval('public',True)
    server=make_server('127.0.0.1',0,a.app,threaded=True,request_handler=Quiet)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url='http://127.0.0.1:'+str(server.server_port)
    c=requests.Session()
    c.get(url+'/').raise_for_status()
    csrf=a.app.session_interface.get_signing_serializer(a.app).loads(c.cookies['session'])['csrf']
    c.headers.update({'X-CSRF':csrf})
    for mb in map(int,sys.argv[1:]):
        start=time.time()
        total=mb*2**20
        init=c.post(url+'/parts',params=dict(name='t.bin',hours=1,size=total))
        init.raise_for_status()
        meta=init.json()
        u=url+'/parts/'+meta['id']
        c.headers['X-Resume']=meta['token']
        h=hashlib.sha256()
        for n,off in enumerate(range(0,total,meta['unit'])):
            buf=os.urandom(min(total-off,meta['unit']))
            h.update(buf)
            c.post(u+'/'+str(n),headers={'X-Digest':hashlib.sha256(buf).hexdigest()},data=buf,timeout=60).raise_for_status()
        res=c.post(u+'/finish')
        res.raise_for_status()
        link=res.json()['link']
        digest=hashlib.sha256()
        with c.get(url+link,stream=True,timeout=60) as d:
            d.raise_for_status()
            for b in d.iter_content(262144):digest.update(b)
        assert digest.digest()==h.digest()
        rg=c.get(url+link,headers={'Range':'bytes=-80'})
        assert rg.status_code==206 and rg.content==buf[-80:]
        assert client.post('/manage',data={'action':'delete','id':link.split('/')[-1],'csrf':'qa'}).status_code==302
        print('PASS SHA256 + range',mb,'MiB',round(time.time()-start,2),'s')
    server.shutdown()

    a.db.close()
