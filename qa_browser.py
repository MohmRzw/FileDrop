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
    app.setval('public',True)
    app.app.config['SESSION_COOKIE_SECURE']=False
    server=make_server('127.0.0.1',0,app.app,threaded=True)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url='http://127.0.0.1:'+str(server.server_port)
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome')
        p=b.new_page(locale='fa-IR',viewport={'width':1366,'height':900})
        p.set_default_timeout(7500)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(url+'/admin')
        p.fill('[name=password]','admin')
        p.click('.primary')
        p.wait_for_url(url+'/admin')
        p.goto(url+'/admin#settings')
        p.locator('#space:not(:empty)').wait_for(state='attached')
        p.select_option('[name=fullFile]','0')
        p.select_option('[name=smart]','0')
        p.select_option('[name=fullDisk]','2')
        p.click('.choices button:has-text("75%")')
        assert p.input_value('[name=percent]')=='75'
        slider=p.locator('.slider-box:visible input[type=range]').first
        slider.focus()
        slider.press('End')
        assert p.input_value('[name=percent]')=='100'
        slider.scroll_into_view_if_needed()
        rect=slider.bounding_box()
        p.mouse.move(rect['x']+10,rect['y']+18)
        p.mouse.down()
        p.mouse.move(rect['x']+rect['width']*.45,rect['y']+18,steps=6)
        p.mouse.up()
        assert 30<int(p.input_value('[name=percent]'))<70
        p.click('.profiles button:nth-of-type(1)')
        assert p.input_value('[name=chunk]')=='2'
        p.click('.profiles button:nth-of-type(2)')
        p.locator('#transfer-settings').screenshot(path='../allocation.png')
        p.select_option('[name=fullDisk]','1')
        p.fill('[name=limit]','9999999')
        p.select_option('[name=unit]','GB')
        p.click('#transfer-settings .primary')
        p.wait_for_selector('output:not([hidden])')
        assert app.config('limit')==512
        p.fill('[name=limit]','1')
        p.click('#transfer-settings .primary')
        p.wait_for_timeout(500)
        assert app.config('limit')==1024,errors
        p.select_option('[name=fullDisk]','1')
        p.select_option('[name=fullFile]','1')
        p.fill('[name=reserve]','0')
        p.once('dialog',lambda d:d.accept())
        with p.expect_response(lambda r:r.url.endswith('/manage')) as saved:
            p.click('#transfer-settings .primary')
        assert saved.value.status==302
        assert app.config('fullDisk') and app.config('fullFile') and app.config('reserve')==0
        p.reload()
        p.locator('#space:not(:empty)').wait_for(state='attached')
        assert p.locator('[name=quota]').evaluate('(x)=>x.readOnly')
        p.locator('#transfer-settings').screenshot(path='../settings-transfers.png')
        for width in (320,360,390,430,768,1024,1366,1440,1920):
            p.set_viewport_size(dict(width=width,height=900))
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        p.locator('#fd-version').click()
        p.locator('#release[open]').wait_for()
        p.wait_for_timeout(500)
        p.screenshot(path='../fd-version.png')
        p.keyboard.press('Escape')
        p.goto(url)
        p.set_input_files('#file',dict(name='sample.bin',mimeType='application/octet-stream',buffer=b'x'*9000000))
        p.evaluate("document.querySelector('#send').requestSubmit()")
        p.wait_for_selector('#result [data-url]')
        assert app.db.execute('select size from files').fetchone()[0]==9000000
        # Drop the second piece, reload and reselect the same file from disk.
        sample=Path(folder)/'resume-test.bin'
        sample.write_bytes(os.urandom(8500000))
        app.setval('parallel',1)
        app.setval('retries',0)
        p.reload()
        p.route('**/parts/*/1',lambda r:r.abort())
        def start_file():
            p.set_input_files('#file',str(sample))
            p.evaluate("document.querySelector('#send').requestSubmit()")
        start_file()
        p.get_by_text('تلاش مجدد',exact=True).wait_for()
        assert app.db.execute('select count(*) from pieces').fetchone()==(1,)
        p.unroute('**/parts/*/1')
        p.reload()
        requests=[]
        p.on('request',lambda r:requests.append(r.url))
        p.once('dialog',lambda d:d.accept())
        start_file()
        p.wait_for_selector('#result [data-url]')
        assert any(u.endswith('/status') for u in requests)
        assert not any(u.endswith('/0') for u in requests)
        key=app.db.execute("select id from files where name='resume-test.bin'").fetchone()[0]
        assert sample.read_bytes()==(Path(folder)/key).read_bytes()
        p.goto(url)
        p.set_viewport_size(dict(width=1366,height=950))
        p.click('#texttab')
        payload='سلام 👋\n<script>document.title="test"</script>'
        p.fill('#message',payload)
        assert not p.is_checked('#direct-text')
        p.check('#direct-text')
        p.wait_for_timeout(1900)
        p.screenshot(path='../raw-form.png',full_page=True)
        p.click('#submit')
        p.wait_for_selector('#result [data-url]')
        target=p.locator('#result [data-url]').get_attribute('data-url')
        r=p.goto(target)
        assert r.headers['content-type'].startswith('text/plain')
        assert p.locator('body').inner_text()==payload
        p.goto(url+'/admin')
        for section in ['dash','files','transfers','storage','events','security','settings']:
            p.goto(url+'/admin#'+section)
            p.locator('#'+section).wait_for()
            p.wait_for_timeout(180)
            p.screenshot(path='../fd-final-'+section+'.png',full_page=True)
            for w in (320,360,390,430,768,1024,1366,1440,1920):
                p.set_viewport_size(dict(width=w,height=900))
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(section,w)
            p.set_viewport_size(dict(width=1366,height=950))
        assert not errors,errors
        b.close()
        server.shutdown()
        app.db.close()
        print('PASS')
