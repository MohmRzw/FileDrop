"""Run with a local disposable TLS pair only, never against production."""
from pathlib import Path
import os,sys,tempfile,subprocess,time,hashlib,sqlite3,secrets,re,requests,socket
from werkzeug.security import generate_password_hash

with tempfile.TemporaryDirectory(dir='.') as store:
    root=Path(store)
    pwd=secrets.token_urlsafe()
    for role in ['admin','upload']:
        (root/role).write_text(generate_password_hash(pwd))
    key,cert=str(root/'key'),str(root/'cert')
    subprocess.run(['openssl','req','-new','-newkey','rsa:2048','-x509','-nodes','-keyout',key,'-out',cert,'-days','1','-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1'],stderr=subprocess.DEVNULL,check=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        addr='127.0.0.1:'+str(sock.getsockname()[1])
    url='https://'+addr
    def start():
        global proc
        proc=subprocess.Popen([sys.executable,'-m','gunicorn','--threads','6','--certfile',cert,'--keyfile',key,'--bind',addr,'app:app'],env=dict(os.environ,STORE=store))
        c=requests.Session()
        c.verify=cert
        for i in range(40):
            try:
                r=c.get(url+'/',timeout=2)
                if r.ok:break
            except requests.RequestException:pass
            time.sleep(.25)
        with sqlite3.connect(root/'db') as db:db.execute("INSERT OR REPLACE INTO config VALUES ('public','true')")
        token=re.search('data-token="([^"]+)"',c.get(url+'/').text)[1]
        c.headers['X-CSRF']=token
        return c
    def stop():
        proc.terminate()
        proc.wait(25)
    try:
        c=start()
        first=os.urandom(8*2**20)
        t=c.post(url+'/parts?name=resume.bin&hours=1&size='+str(len(first)+4)).json()
        u=url+'/parts/'+t['id']+'/'
        def piece(i,b):
            c.post(u+str(i),data=b,headers={'X-Resume':t['token'],'X-Digest':hashlib.sha256(b).hexdigest()}).raise_for_status()
        piece(0,first)
        stop()
        c=start()
        c.headers['X-Resume']=t['token']
        assert c.post(u+'status').json()['parts']==[[0,hashlib.sha256(first).hexdigest()]]
        piece(1,b'done')
        result=c.post(u+'finish').json()
        assert c.get(url+result['link']).content==first+b'done'
        print('TLS, Gunicorn restart, resume, full byte comparison passed')
    finally:
        if proc.poll() is None:stop()
