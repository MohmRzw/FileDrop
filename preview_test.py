from playwright.sync_api import sync_playwright
from pathlib import Path
Path('screens').mkdir(exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    page=b.new_page()
    page.set_default_timeout(3500)
    page.on('pageerror',lambda e:print(e))
    import os
    url=os.getenv('DEMO_URL','http://127.0.0.1:5179')
    page.on('response',lambda r:print('HTTP',r.status) if r.status>=400 else None)
    def snap(name):
        for w in (360,390,768,1920,1366):
            page.set_viewport_size(dict(width=w,height=850))
            page.evaluate('document.fonts.ready')
            if page.evaluate('document.documentElement.scrollWidth>innerWidth'): print('overflow',name,w)
            page.screenshot(path='screens/'+name+str(w)+'.png',full_page=True)
    page.goto(url)
    snap('upload')
    page.set_input_files('#file','README.md')
    snap('queue')
    page.click('#access')
    page.fill('#pw','demo')
    page.fill('#cap','1')
    page.click('#apply')
    page.click('#submit')
    link=page.input_value('#result input')
    snap('success')
    page.goto(link)
    snap('download')
    page.fill('[name=pw]','demo')
    with page.expect_download(): page.click('.primary')
    assert page.request.get(link).status==404
    page.goto(url+'/admin')
    snap('login')
    page.fill('[name=password]','Preview-2026!')
    page.click('.primary')
    for tab in ('dash','files','storage','settings','events','security'):
        page.click('aside a[href="#'+tab+'"]')
        page.wait_for_selector('#'+tab)
        snap(tab)
    b.close()
