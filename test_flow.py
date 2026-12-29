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
    assert app.config('public') is False  # Existing credential files stay private.
    app.setval('public',True)
    app.app.config['SESSION_COOKIE_SECURE']=False
    server=make_server('127.0.0.1',0,app.app)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url='http://127.0.0.1:'+str(server.server_port)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome' if os.name=='nt' else None)
        page=browser.new_page(locale='fa-IR')
        page.set_default_timeout(4000)
        for role in ('upload','admin'):
            page.goto(url+('/admin' if role=='admin' else '/'))
            if role=='admin':
                page.fill('[name=password]',role)
                page.click('.primary')
            else:
                assert page.locator('#file').count()==1
                assert page.evaluate("async () => (await document.fonts.load('15px Estedad')).length>0")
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
        page.goto(url+'/admin#settings')
        visitor=browser.new_page(locale='fa-IR')
        visitor.goto(url)
        token=visitor.get_attribute('#send','data-token')
        assert visitor.request.post(url+'/access',headers={'X-CSRF':token},form={'mode':'open'}).status==403
        page.click('.access-switch span')
        for field in ('password','confirm'):
            page.fill('.access-card [name='+field+']','secret-for-test')
        page.click('.access-card button')
        page.wait_for_selector('.access-card [role=status]')
        assert app.config('public') is False
        assert visitor.request.post(url+'/upload?name=a.txt&hours=1',headers={'X-CSRF':token},data=b'abc').status==403
        visitor.reload()
        visitor.fill('[name=password]','secret-for-test')
        visitor.click('.primary')
        visitor.wait_for_selector('#send')
        page.click('.access-switch span')
        page.check('[name=confirm_public]')
        page.click('.access-card button')
        page.wait_for_url('**/admin?access=saved#settings')
        page.wait_for_selector('#require-pass:not(:checked)',state='attached')
        assert app.config('public') is True
        anon=browser.new_page(locale='fa-IR')
        anon.goto(url)
        assert anon.locator('#send').count()==1
        anon.set_viewport_size(dict(width=390,height=844))
        anon.click('[data-hours="1"]')
        anon.select_option('#limit-mode','1')
        anon.click('#lock')
        anon.fill('#pw','private-test')
        anon.click('#annotate')
        anon.fill('#note','برای تست')
        anon.click('#texttab')
        anon.fill('#message','private text')
        anon.click('#submit')
        one=anon.input_value('#result input')
        anon.get_by_text('ارسال بعدی',exact=True).click()
        assert anon.input_value('#hours')=='24'
        assert anon.input_value('#limit-mode')=='0'
        assert not anon.is_checked('#lock') and not anon.input_value('#pw')
        assert not anon.is_checked('#annotate') and not anon.input_value('#note')
        anon.goto(one)
        assert 'برای تست' in anon.inner_text('body')
        anon.fill('[name=pw]','private-test')
        with anon.expect_download() as download:
            anon.click('.primary')
        assert download.value.path().read_bytes()==b'private text'
        assert anon.request.get(one).status==404
        anon.goto(url+'/admin')
        assert anon.locator('[name=password]').count()==1
        app.db.execute('UPDATE files SET expires=1')
        assert page.request.get(link).status==404
        app.cleanup()
        assert not Path(folder,link.split('/')[-1]).exists()
        # Simulate a broken first font URL and a late fallback response.
        import time
        def delayed(route):
            time.sleep(2.25)
            route.continue_()
        page.route('**/ui.woff2*',lambda r:r.abort())
        page.route('**/estedad.woff2*',delayed)
        for endpoint in ['/', '/admin']:
            page.goto(url+endpoint)
            assert page.evaluate("""async () => (await document.fonts.load('700 16px Estedad','فایل')).length &&
                getComputedStyle(document.body).fontFamily.startsWith('Estedad') &&
                getComputedStyle(document.querySelector('#takeoff')).display==='none'""")
        browser.close()
    server.shutdown()
    app.db.close()
print('OK')
