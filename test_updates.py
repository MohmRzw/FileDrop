from pathlib import Path
from unittest.mock import patch
import io,json,os,tempfile,time,pyotp
from werkzeug.security import generate_password_hash
import updates

def fake(tag,draft=False,pre=False):
    return dict(tag_name=tag,draft=draft,prerelease=pre,body='<b>notes</b>',published_at='2026-01-01')
def response():
    return io.BytesIO(json.dumps([fake('v1.1.1'),fake('v2.0.0',True),fake('v1.4.0',False,True),
                                  fake('v1.1.2'),fake('v3.0.0-beta')]).encode())

with patch('urllib.request.urlopen',side_effect=lambda *a,**kw:response()):
    assert updates.releases('v1.1.0')['latest']=='v1.1.2'
    assert not updates.releases('v1.1.10')['available']
    with tempfile.TemporaryDirectory(dir='.') as d:
        root=Path(d)
        os.environ['STORE']=d
        for role in ['admin','upload']:
            (root/role).write_text(generate_password_hash('fixture'))
        cache=root/'versions.json'
        for invalid in ['{','null','[]','{"latest":42}','{"latest":"v1.1.1","checked":"bad"}']:
            cache.write_text(invalid)
            assert updates.read_cache(cache)=={}
        import app as a
        a.app.testing=True
        secret=pyotp.random_base32()
        a.setval('otp',secret)
        c=a.app.test_client()
        with c.session_transaction() as s:s.update(admin=True,csrf='test')
        p='/admin/version'
        assert a.app.test_client().get(p).status_code==403
        c.get(p)
        for _ in range(40):
            state=c.get(p).json
            if not state['checking']:break
            time.sleep(.05)
        assert state['available'] and state['latest']=='v1.1.2'
        marker=root/'ready'
        marker.touch()
        args=dict(action='update',password='fixture',version='v1.1.2',delay=1,csrf='test')
        with patch.object(updates,'Path',side_effect=lambda s:marker if str(s).endswith('ready') else root/'none'):
            assert c.post(p,data=dict(args,version='v1.1.1')).status_code==409
            assert c.post(p,data=args).status_code==403
            args['code']=pyotp.TOTP(secret).now()
            assert c.post(p,data=dict(args,password='wrong')).status_code==403
            assert c.post(p,data=args).json['queued']
            job=json.loads((root/'update-request.json').read_text())
            assert job['after']>time.time()+3500 and set(job)=={'tag','after'}
            assert c.post(p,data=args).status_code==409
            assert not c.post(p,data={'action':'cancel','csrf':'test'}).json['queued']
        with patch('urllib.request.urlopen',side_effect=TimeoutError):
            with patch('updates.time.time',return_value=time.time()+90):
                c.post(p,data={'action':'check','csrf':'test'})
                for _ in range(50):
                    status=c.get(p).json
                    if not status['checking']:break
                    time.sleep(.02)
                assert status['error'] and status['latest']=='v1.1.2'
        a.db.close()
print('PASS versions, filters, admin, confirmation, TOTP, scheduling, duplicate, cancellation')
