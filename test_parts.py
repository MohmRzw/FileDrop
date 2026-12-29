import tempfile, os, hashlib, shutil
from pathlib import Path
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from concurrent.futures import ThreadPoolExecutor

with tempfile.TemporaryDirectory() as folder:
    os.environ['STORE']=folder
    for role in ('upload','admin'):
        Path(folder,role).write_text(generate_password_hash('testing only'))
    import app as a
    a.app.testing=True
    def client():
        c=a.app.test_client()
        with c.session_transaction() as session:
            session.update(admin=True,csrf='ok')
        return c
    c=client()
    MB=2**20
    assert a.config('fullFile')==a.config('fullDisk')==a.config('smart')==1
    args=dict(fullFile=0,fullDisk=0,smart=0,title='Demo',theme='mint',action='settings',headline='title',blocked='exe',quota=100,csrf='ok')
    def setmax(n):return c.post('/manage',data=dict(args,limit=n,unit='GB'))
    with patch('shutil.disk_usage',return_value=shutil._ntuple_diskusage(0,0,27*1024*MB)):
        assert setmax(26).status_code==302
        assert setmax(27).json['maximum']==26*1024
        assert a.config('limit')==26*1024
        args['quota']=2000
    with patch('shutil.disk_usage',return_value=shutil._ntuple_diskusage(0,0,3000*1024*MB)):
        assert c.post('/manage',data=dict(args,limit=1,unit='TB')).status_code==302
        assert a.config('limit')==1048576
        assert setmax(1500).status_code==302
        assert setmax(2001).json['maximum']==2000*1024
    with patch('shutil.disk_usage',return_value=shutil._ntuple_diskusage(0,0,23*1024*MB+321)):
        assert c.post('/manage',data=dict(args,limit=512,quota=10,fullDisk=1,fullFile=1,reserve=0)).status_code==302
        assert a.capacity()['maximum']==23*1024*MB+321-512*MB
        assert c.post('/manage',data=dict(args,limit=512,quota=10,fullDisk=0,fullFile=0,reserve=1)).status_code==302
        assert a.capacity()['maximum']==10*1024*MB
    with patch('shutil.disk_usage',return_value=shutil._ntuple_diskusage(100*1024*MB,0,80*1024*MB)):
        assert a.capacity(full=2,percent=30)['maximum']==30*1024*MB
        assert a.capacity(full=1,smart=1)['guard']==2*1024*MB
        assert a.capacity(full=1,smart=0,reserve=0)['guard']==512*MB
    data=b'x'*MB
    a.setval('chunk',1)
    start='/parts?hours=1&cap=2&name=test.bin&size='+str(len(data)+1)
    headers={'X-CSRF':'ok'}
    assert c.post(start).status_code==403
    t=c.post(start,headers=headers).json
    path='/parts/'+t['id']+'/'
    assert c.post(path+'status',headers=headers).status_code==403
    headers['X-Resume']=t['token']
    assert c.post(path+'finish',headers=headers).status_code==409
    assert c.post(path+'0',headers=dict(headers,**{'X-Digest':'0'*64}),data=data).status_code==422
    def send(i):
        buf=data if i==0 else b'y'
        return client().post(path+str(i),headers=dict(headers,**{'X-Digest':hashlib.sha256(buf).hexdigest()}),data=buf).status_code
    with ThreadPoolExecutor(2) as workers:
        assert list(workers.map(send,[1,0]))==[200,200]
    assert send(1)==200
    assert len(client().post(path+'status',headers=headers).json['parts'])==2
    assert a.capacity()['reserved']==len(data)+1
    a.setval('limit',1)
    assert c.post(path+'finish',headers=headers).status_code==413
    a.setval('limit',512)
    link=c.post(path+'finish',headers=headers).json['link']
    assert c.post(path+'finish',headers=headers).json['link']==link
    assert c.get(link).data==data+b'y'
    assert c.get(link,headers={'Range':'bytes=0-2'}).data==b'xxx'
    assert c.get(link).status_code==404
    assert a.capacity()['reserved']==0
    t=c.post(start,headers=headers).json
    headers['X-Resume']=t['token']
    assert c.post('/parts/'+t['id']+'/cancel',headers=headers).status_code==200
    assert not list(Path(folder).glob('*.partial'))
    a.setval('checkUpdates',0)
    assert c.get('/admin/version').json['ready']==False
    assert c.post('/admin/version',headers=headers,data={'action':'update'}).status_code==409
    a.db.close()
    print('PASS disk and quota limits, 1500 GiB simulated, CSRF, token, digest, parallel, retry, policy changes, range, cap, cancel, update guard')
