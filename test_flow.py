import os,tempfile,threading
from pathlib import Path
from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as folder:
    os.environ['STORE']=folder
    for role in ('admin','upload'):
        Path(folder,role).write_text(generate_password_hash(role))
    import app
    app.app.config['SESSION_COOKIE_SECURE']=False
    server=make_server('127.0.0.1',0,app.app)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url='http://127.0.0.1:'+str(server.server_port)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome' if os.name=='nt' else None)
        page=browser.new_page()
        page.set_default_timeout(4000)
        for role in ('upload','admin'):
            page.goto(url+('/admin' if role=='admin' else '/'))
            page.fill('[name=password]',role)
            page.click('.primary')
            if role=='upload':
                page.set_input_files('#file',dict(name='sample.txt',mimeType='text/plain',buffer=b'example'))
                page.click('#submit')
                page.wait_for_selector('#result input')
                link=page.input_value('#result input')
                assert page.request.get(link).body()==b'example'
                assert page.request.post(url+'/manage').status==403
            else:
                page.click('aside a[href="#files"]')
                page.click('.item summary')
                page.click('[value=toggle]')
                assert page.request.get(link).status==404
                page.click('.item summary')
                page.click('[value=toggle]')
                assert page.request.get(link).status==200
            for w in (390,1366):
                page.set_viewport_size(dict(width=w,height=900))
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        app.db.execute('UPDATE files SET expires=1')
        assert page.request.get(link).status==404
        app.cleanup()
        assert not Path(folder,link.split('/')[-1]).exists()
        browser.close()
    server.shutdown()
    app.db.close()
print('OK')
