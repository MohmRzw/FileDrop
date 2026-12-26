import os,tempfile,sys,time,secrets,datetime
from pathlib import Path
from werkzeug.security import generate_password_hash
folder=tempfile.TemporaryDirectory()
os.environ.update(STORE=folder.name,FD_DEMO='1')
for role in ('admin','upload'):
    Path(folder.name,role).write_text(generate_password_hash('Preview-2026!'))
import app
app.app.config.update(SESSION_COOKIE_SECURE=False,TRUSTED_HOSTS=['127.0.0.1','localhost'])
app.setval('public',True)
for i in range(7):
    for k in range([8,18,13,21,15,23,10][i]):
        app.db.execute('INSERT INTO traffic VALUES(?,?,?)',((datetime.datetime.now(datetime.timezone.utc).date()-datetime.timedelta(days=i)).isoformat(),'up' if k%3 else 'down',100))
for i,n in enumerate(['FileDrop.svg','Notes.txt','Guide.txt']):
    key=secrets.token_urlsafe(24)
    data=Path('static/folder.svg').read_bytes() if not i else b'FileDrop preview'
    (app.root/key).write_bytes(data)
    app.db.execute('INSERT INTO files VALUES(?,?,?,?,1,0)',(key,n,len(data),int(time.time())+86400*(i+1)))
    app.log('آپلود '+n)
app.app.run(port=5179,host='127.0.0.1')
