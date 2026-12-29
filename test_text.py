"""Public direct text policy and stream tests on disposable data."""
import hashlib,os,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from werkzeug.security import generate_password_hash

with tempfile.TemporaryDirectory(dir='.') as folder:
    os.environ['STORE']=folder
    for role in ('admin','upload'):
        Path(folder,role).write_text(generate_password_hash('temporary'))
    import app as a
    a.app.testing=True
    a.setval('public',True)
    a.setval('checkUpdates',0)
    c=a.app.test_client()
    with c.session_transaction() as s:s['csrf']='token'
    headers={'X-CSRF':'token'}
    body='سلام دنیا\n<script>alert(1)</script>\n❤️'.encode()
    def send(raw=1,name='note.txt',data=body,cap=0,pw=''):
        return c.post('/upload',query_string=dict(hours=1,direct=raw,name=name,cap=cap),
                      headers=dict(headers,**{'X-Password':pw}),data=data)
    regular=send(0).json
    assert c.get(regular['link']).mimetype=='application/octet-stream'
    assert c.get(regular['share']).status_code==200
    for name,data in [('a.html',body),('a.txt',b'\xff'),('a.txt',b'a\0'),('a.txt',b'x'*(2**21+1)),('a.txt',b'')]:
        assert send(name=name,data=data).status_code==400
    for name in ['hello.TXT','متن ۱ 😊.txt']:
        item=send(name=name).json
        r=c.get(item['share'],follow_redirects=True)
        assert r.status_code==200 and r.data==body and r.mimetype=='text/plain'
        assert 'sandbox' in r.headers['Content-Security-Policy'] and r.headers['X-Content-Type-Options']=='nosniff'
        assert 'inline' in r.headers['Content-Disposition']
        r.close()
        with c.get(item['link']+'?download=1') as dl:
            assert 'attachment' in dl.headers['Content-Disposition']
        key=item['link'].split('/')[-1]
        a.db.execute('update files set enabled=0 where id=?',(key,))
        assert c.get(item['link']).status_code==404
        a.db.execute('update files set enabled=1,expires=0 where id=?',(key,))
        assert c.get(item['link']).status_code==404
        a.cleanup()
        assert not a.direct(key)
    dl=send(pw='protected').json['link']+'?download=1'
    assert '?download=1' in c.get(dl,follow_redirects=True).text
    with c.post(dl,data=dict(csrf='token',pw='protected')) as response:
        assert 'attachment' in response.headers['Content-Disposition']
    item=send(cap=1,pw='correct').json
    assert c.get(item['link']).status_code==302
    assert c.get(item['share']).status_code==200
    for pw,code in [('wrong',403),('correct',200),('correct',404)]:
        r=c.post(item['link'],data={'csrf':'token','pw':pw})
        assert r.status_code==code
        if code==200:assert r.data==body
    item=send(cap=1).json
    assert c.head(item['link']).status_code==200
    def hit(_):
        with a.app.test_client() as guest:
            r=guest.get(item['link'])
            r.close()
            return r.status_code
    with ThreadPoolExecutor(max_workers=10) as pool:
        assert sorted(pool.map(hit,range(10)))==[200]+[404]*9
    t=c.post('/parts?hours=1&name=a.txt&direct=1&size='+str(len(body)),headers=headers).json
    headers.update({'X-Resume':t['token'],'X-Digest':hashlib.sha256(body).hexdigest()})
    prefix='/parts/'+t['id']
    assert c.post(prefix+'/0',headers=headers,data=body).status_code==200
    for _ in range(2):
        x=c.post(prefix+'/finish',headers=headers).json
        assert x['direct'] and c.get(x['link']).data==body
    link=send(cap=1).json['link']
    assert c.get(link,headers={'Range':'bytes=0-5'}).data==body[:6]
    assert c.get(link).status_code==404
    assert a.app.test_client().get(link,headers={'Range':'bytes=6-'}).status_code==404
    assert c.get(link,headers={'Range':'bytes=6-'}).data==body[6:]
    assert c.get(link,headers={'Range':'bytes=6-'}).status_code==404
    a.db.close()
    print('PASS raw UTF-8, attachment, protected access, expiry, parallel one-time limit, chunk and retry')
