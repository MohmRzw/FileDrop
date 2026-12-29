"""Disposable Linux Docker host. Exercise deployment without publishing any release."""
import sqlite3, json, hashlib, tarfile
import os, tempfile, subprocess, secrets, shutil, sys
from pathlib import Path
if os.getenv('FD_UPDATE_TEST')!='1' or os.geteuid()!=0: raise SystemExit('Disposable host only')
import update_host as u
from unittest.mock import patch
src=Path.cwd()
with tempfile.TemporaryDirectory(dir='/opt') as tmp:
    root=Path(tmp)
    name='fdqa-'+secrets.token_hex(5)
    os.chdir(root)
    cli=root/'cli'
    cli.write_text('previous')
    u.ROOT=root
    u.DATA=root/'data'
    u.JOB=u.DATA/'update-request.json'
    u.NAME=name
    u.STATE=root/'upgrade'
    for folder in [u.STATE,u.DATA,root/'tls']:
        folder.mkdir()
        os.chown(folder,14567,14567)
    for role in ('admin','upload'):
        (u.DATA/role).write_text('disabled-test')
    (u.DATA/'probe').write_text('original')
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-keyout','tls/privkey.pem','-out','tls/fullchain.pem'],stderr=subprocess.DEVNULL,check=True)
    for f in Path('tls').iterdir():os.chown(f,14567,14567)
    actual=u.cmd
    label='filedrop.owner='+tmp
    def run(*args):
        if args[:2]==('docker','build'):args=['docker','build','--network','host',*args[2:]]
        if args[:2]==('docker','run'):
            args=list(args)
            port=args.index('-p')+1
            assert args[port]=='127.0.0.1:29444:8443'
        args=[str(cli) if str(s)=='/usr/local/bin/filedrop' else s for s in args]
        return actual(*args)
    u.cmd=run
    u.Path=lambda s:cli if str(s)=='/usr/local/bin/filedrop' else Path(s)
    try:
        actual('docker','run','-d','--name',name,'--label',label,'-p','127.0.0.1:29444:8443','-v',tmp+'/data:/data','-v',tmp+'/tls:/tls:ro','filedrop-local:1.0.15')
        assert u.healthy()
        with sqlite3.connect(u.DATA/'db') as db:
            db.execute("insert into files values ('fixture','note.txt',8,4102444800,1,1)")
            db.execute("insert into policy values ('fixture','hash',3,'test')")
            db.execute("insert or replace into config values ('otp',?)",(json.dumps('AAAAAAAAAAAAAAAA'),))
            db.execute("update settings set title='Migration QA',theme='sky'")
            db.execute("insert into log values (100,'migration event')")
        (u.DATA/'fixture').write_bytes(b'testdata')
        def preserved():
            with sqlite3.connect(u.DATA/'db') as db:
                assert db.execute('select * from files where id="fixture"').fetchone()==('fixture','note.txt',8,4102444800,1,1)
                assert db.execute('select * from policy where id="fixture"').fetchone()==('fixture','hash',3,'test')
                assert json.loads(db.execute("select value from config where key='otp'").fetchone()[0])=='AAAAAAAAAAAAAAAA'
                assert db.execute('select * from settings').fetchone()==('Migration QA','sky')
                assert db.execute("select count(*) from log where event='migration event'").fetchone()==(1,)
            assert (u.DATA/'fixture').read_bytes()==b'testdata'
            assert all((u.DATA/r).read_text()=='disabled-test' for r in ['upload','admin'])
        with patch.object(u,'healthy',return_value=False):
            try:u.deploy('v1.1.0',src)
            except RuntimeError as e:assert 'Health check' in str(e)
            else:raise AssertionError()
        assert u.healthy() and (u.DATA/'probe').read_text()=='original'
        print('Rollback after failed health check PASS',flush=True)
        u.time.sleep(2)
        u.KEY=root/'fixture.pub'
        subprocess.run(['openssl','genpkey','-algorithm','RSA','-pkeyopt','rsa_keygen_bits:2048','-out','temporary.pem'],check=True,stderr=subprocess.DEVNULL)
        actual('openssl','pkey','-in','temporary.pem','-pubout','-out',str(u.KEY))
        with tarfile.open('filedrop.tar.gz','w:gz') as t:
            for rel in ['Dockerfile','.dockerignore','filedrop','app.py','requirements.txt','transfers.py','updates.py','static','templates','passwords.py','update_host.py']:
                t.add(src/rel,arcname=rel)
            t.add(u.KEY,arcname='release.pub')
        Path('release.json').write_text(json.dumps(dict(repository=u.REPO,version='v1.1.0',sha256=hashlib.sha256(Path('filedrop.tar.gz').read_bytes()).hexdigest())))
        actual('openssl','dgst','-sha256','-sign','temporary.pem','-out','release.json.sig','release.json')
        sys.argv=['qa','migrate',str(root)]
        with patch('builtins.input',return_value='UPGRADE'):
            u.main()
        preserved()
        assert u.healthy() and (u.DATA/'probe').read_text()=='original'
        print('1.0.15 -> 1.1.0 local image upgrade PASS',flush=True)
        sys.argv=['qa','rollback']
        with patch('builtins.input',return_value='RESTORE'):
            u.main()
        assert u.healthy() and cli.read_text()=='previous' and (u.DATA/'probe').read_text()=='original'
        preserved()
        print('Manual rollback PASS')
    finally:
        for container in actual('docker','ps','-aq','--filter','label='+label).split():
            actual('docker','rm','-f',container)
        os.chdir(src)
