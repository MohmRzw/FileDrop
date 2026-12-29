"""Space, chunk boundaries and concurrent transfers. Real writes remain small."""
import os
import time
import tempfile
import shutil
import hashlib
import statistics
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from werkzeug.security import generate_password_hash

MB=2**20
with tempfile.TemporaryDirectory(dir='.') as folder:
    os.environ['STORE']=folder
    for role in ('admin','upload'):
        Path(folder,role).write_text(generate_password_hash('test-only'))
    import app as a
    def client(n):
        c=a.app.test_client()
        with c.session_transaction() as s:
            s.update(csrf=str(n),admin=True)
        c.environ_base['HTTP_X_CSRF']=str(n)
        return c
    c=client(0)
    base=dict(fullFile=0,fullDisk=0,title='test',theme='mint',action='settings',headline='caption',blocked='exe',quota=150,chunk=1)
    def begin(c,size,n='file.txt'):
        return c.post('/parts',query_string=dict(hours=1,name=n,size=size))
    def cancel(c,r):
        assert c.post('/parts/'+r.json['id']+'/cancel',headers={'X-Resume':r.json['token']}).status_code==200
    with patch('shutil.disk_usage',return_value=shutil._ntuple_diskusage(0,0,200*1024*MB)):
        for limit in (1,100,256,512,513,1024,2048,5120,10240,20480,51200,102400,749):
            assert c.post('/manage',data=dict(base,limit=limit)).status_code==302
            for delta in [-1,0,1]:
                r=begin(c,limit*MB+delta)
                if delta>0:assert r.status_code==413
                else:
                    assert r.status_code==200
                    cancel(c,r)
    print('PASS 39 admissions (mock disk, metadata only)')
    a.setval('reserve',0)
    a.setval('fullDisk',1)
    a.setval('fullFile',1)
    if os.environ.get('FD_SMALL_FS'):
        free=shutil.disk_usage(folder).free
        assert 20*MB<free<100*MB
        first=begin(c,a.capacity()['maximum']-2*MB)
        assert first.status_code==200 and begin(c,4*MB).status_code==413
        cancel(c,first)
        assert begin(c,free+1).status_code==413
        print('PASS isolated low-space reservation')
    assert begin(c,0).status_code==400
    assert begin(c,42,'file.exe').status_code==400
    def upload(n):
        c=client(n)
        payload=os.urandom(300000)
        r=begin(c,len(payload),'نام مشترک 🟢.zip').json
        h={'X-Resume':r['token'],'X-Digest':hashlib.sha256(payload).hexdigest()}
        prefix='/parts/'+r['id']
        assert c.post(prefix+'/0',data=payload,headers=h).status_code==200
        link=c.post(prefix+'/finish',headers=h).json['link']
        with c.get(link) as result:assert result.data==payload
        return link
    for users in [1,2,5,10]:
        start=time.monotonic()
        with ThreadPoolExecutor(users) as pool:
            links=list(pool.map(upload,range(1,users+1)))
        assert len(set(links))==users
        print('PASS concurrent clients',users,round(time.monotonic()-start,3),'s')
        for link in links:
            assert c.post('/manage',data=dict(action='delete',id=link.split('/')[-1])).status_code==302
    r=begin(c,333).json
    a.db.execute('UPDATE transfers SET touched=0')
    a.purge()
    assert a.capacity()['reserved']==0
    assert not list(Path(folder).glob('*.partial'))
    a.db.close()
