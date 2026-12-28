import os, secrets, sqlite3, time, shutil, threading
from pathlib import Path
from flask import Flask, request, session, abort, render_template, redirect, send_file, g
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
@app.template_filter("fa_number")
def fa_number(n):
    return str(n).translate(str.maketrans("0123456789","۰۱۲۳۴۵۶۷۸۹"))

root = Path(os.getenv("STORE", "data")).resolve()
root.mkdir(exist_ok=True)
app.config.update(SECRET_KEY=secrets.token_bytes(32), SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Strict", PERMANENT_SESSION_LIFETIME=14400,
                  MAX_CONTENT_LENGTH=536870912)
db = sqlite3.connect(root/"db", check_same_thread=False, isolation_level=None, cached_statements=0)
lock = threading.RLock()
db.executescript("""
CREATE TABLE IF NOT EXISTS files(id TEXT PRIMARY KEY,name,size,expires,enabled,hits);
CREATE TABLE IF NOT EXISTS log(t,event);
CREATE TABLE IF NOT EXISTS settings(title,theme);
INSERT INTO settings SELECT 'FileDrop','mint' WHERE NOT EXISTS(SELECT * FROM settings);
""")
def log(event):
    db.execute("INSERT INTO log VALUES(?,?)",(int(time.time()),event))
    db.execute("DELETE FROM log WHERE rowid <= (SELECT max(rowid)-500 FROM log)")

def cleanup():
    with lock:
        for key, in db.execute("SELECT id FROM files WHERE expires<=?",(time.time(),)).fetchall():
            try:
                (root/key).unlink(missing_ok=True)
            except OSError:
                continue
            db.execute("DELETE FROM policy WHERE id=?",(key,))
            db.execute("DELETE FROM files WHERE id=?",(key,))
            log("حذف فایل منقضی")
def worker():
    while True:
        time.sleep(30)
        cleanup()

db.execute("CREATE TABLE IF NOT EXISTS config(key TEXT PRIMARY KEY,value TEXT)")
db.execute("INSERT OR IGNORE INTO config VALUES('public','false')")

if __name__ == "__main__":
    from passwords import setup
    # Interrupted pre-1.0.14 installs may already have a public config row.
    if not (root/"admin").exists():
        db.execute("UPDATE config SET value='false' WHERE key='public'")
    setup(root)
    raise SystemExit

for role in ("admin","upload"):
    if not (root/role).exists(): raise RuntimeError("Initialize passwords with python app.py")
for tmp in root.glob("*.part"): tmp.unlink()

attempts={}
@app.before_request
def before():
    if request.endpoint == 'static' and request.method in ('GET','HEAD'):
        return
    if request.method=="POST":
        if request.path!="/upload": request.max_content_length=16384
        token=request.headers.get("X-CSRF") or (request.form.get("csrf") if request.path!="/upload" else None)
        if not token or token!=session.get("csrf"): abort(403)
    g.style_nonce=secrets.token_urlsafe(18)
    g.csrf=session.setdefault("csrf",secrets.token_hex(24))
    with lock:
        g.title,g.theme=db.execute("SELECT * FROM settings").fetchone()

@app.after_request
def headers(r):
    r.headers.update({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
        "X-Frame-Options":"DENY",
        "Permissions-Policy":"camera=(), microphone=(), geolocation=()",
        "Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'"})
    if hasattr(g, "style_nonce"):
        r.headers["Content-Security-Policy"] += f"; style-src 'self' 'nonce-{g.style_nonce}'"
    if request.endpoint == "static" and r.status_code in (200,304) and (
        request.path.endswith(".woff2") or request.args.get("v")=="13"
    ):
        r.headers["Cache-Control"]="public, max-age=604800"
    return r

def uploader():
    return session.get("upload") and session.get("access_rev")==config("access_rev")

@app.route("/",methods=["GET","POST"])
@app.route("/admin",methods=["GET","POST"])
def page():
    admin=request.path=="/admin"
    role="admin" if admin else "upload"
    error=""
    if request.method=="POST":
        ip=request.remote_addr
        with lock:
            now=time.time()
            for k in list(attempts):
                if attempts[k][-1]<now-300: del attempts[k]
            a=attempts.setdefault(ip,[])
            a[:]=[t for t in a if t>now-300]
            if len(a)>=6: abort(429)
            a.append(now)
        if check_password_hash((root/role).read_text(),request.form.get("password","")) and (not admin or not config("otp") or pyotp.TOTP(config("otp")).verify(request.form.get("code",""))):
            session.clear()
            session.permanent=True
            session[role]=True
            if not admin: session["access_rev"]=config("access_rev")
            with lock: log("ورود مدیر" if admin else "ورود کاربر")
            return redirect(request.path)
        with lock: log("ورود ناموفق")
        error="رمز درست نیست"
    allowed=session.get("admin") or (not admin and (config("public") or uploader()))
    if admin and allowed:
        cleanup()
        rows=db.execute("SELECT * FROM files ORDER BY rowid DESC").fetchall()
        return render_template("admin.html",rows=rows,active=db.execute("SELECT count(*) FROM files LEFT JOIN policy USING(id) WHERE enabled AND (coalesce(cap,0)=0 OR hits<cap)").fetchone()[0],policies={r[0]:r[1:] for r in db.execute("SELECT id,length(pw)>0,cap,note FROM policy")},stats=metrics(),pending=config("pending"),events=db.execute("SELECT * FROM log ORDER BY rowid DESC LIMIT 100").fetchall(),free=round(shutil.disk_usage(root).free/2**30,1),now=time.time())
    return render_template("home.html",admin=admin,allowed=allowed,error=error)

@app.post("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.post("/upload")
def upload():
    if not (config("public") or uploader() or session.get("admin")): abort(403)
    size=request.content_length
    hours=request.args.get("hours",type=float)
    cap=request.args.get("cap",0,type=int)
    password=request.headers.get("X-Password","")
    from urllib.parse import unquote
    pw=generate_password_hash(unquote(password)) if password else ""
    note=request.args.get("note","")[:300]
    if not 0<=cap<=100000: abort(400)
    name=request.args.get("name","")[:180]
    if not size or not name or any(ord(c)<32 or c in "/\\" for c in name) or hours not in (1/6,0.5,1,6,12,24,72,168): abort(400)
    if name.split(".")[-1].lower() in config("blocked").lower().split(","): abort(400)
    if size>config("limit")*1048576 or shutil.disk_usage(root).free<size+2**30: abort(413)
    key=secrets.token_urlsafe(24)
    tmp=root/(key+".part")
    try:
        with tmp.open("xb") as out: shutil.copyfileobj(request.stream,out,262144)
        if tmp.stat().st_size!=size: abort(400)
        with lock:
            if db.execute("SELECT coalesce(sum(size),0) FROM files").fetchone()[0]+size>config("quota")*2**30: abort(413)
            tmp.rename(root/key)
            try:
                db.execute("BEGIN")
                db.execute("INSERT INTO policy VALUES(?,?,?,?)",(key,pw,cap,note))
                record("up",size)
                db.execute("INSERT INTO files VALUES(?,?,?,?,1,0)",(key,name,size,int(time.time()+3600*hours)))
                db.commit()
            except Exception:
                db.rollback()
                (root/key).unlink()
                raise
            log("آپلود "+name)
        return {"link":"/d/"+key,"share":"/f/"+key}
    finally: tmp.unlink(missing_ok=True)

import qrcode, qrcode.image.svg, io, json, csv, datetime, re, pyotp
from flask import Response, url_for
db.executescript("""
CREATE TABLE IF NOT EXISTS policy(id TEXT PRIMARY KEY,pw TEXT,cap INTEGER,note TEXT);
CREATE TABLE IF NOT EXISTS traffic(day TEXT,kind TEXT,size INTEGER);
CREATE TABLE IF NOT EXISTS config(key TEXT PRIMARY KEY,value TEXT);
""")
defaults=dict(public=False,quota=10,limit=512,headline="چی می‌خوای بفرستی؟",blocked="exe,bat,cmd,com,ps1",color="mint")
def config(k):
    row=db.execute("SELECT value FROM config WHERE key=?",(k,)).fetchone()
    return json.loads(row[0]) if row else defaults.get(k)
def setval(k,v):
    db.execute("INSERT OR REPLACE INTO config VALUES(?,?)",(k,json.dumps(v)))
def record(kind,size):
    db.execute("INSERT INTO traffic VALUES(date('now'),?,?)",(kind,size))
@app.context_processor
def context():
    return dict(opt={k:config(k) for k in defaults},two=bool(config('otp')),demo=os.getenv('FD_DEMO')=='1')
def metrics():
    return db.execute("SELECT day,sum(kind='up'),sum(kind='down'),sum(size) FROM traffic WHERE day>=date('now','-29 days') GROUP BY day ORDER BY day DESC LIMIT 30").fetchall()
def lookup(key):
    row=db.execute("SELECT f.name,f.size,f.expires,f.hits,p.pw,p.cap,p.note FROM files f LEFT JOIN policy p USING(id) WHERE f.id=? AND enabled AND expires>?",(key,time.time())).fetchone()
    if not row or row[5] and row[3]>=row[5]: abort(404)
    return row
@app.get('/f/<key>')
def share(key):
    return render_template('share.html',key=key,row=lookup(key))
@app.errorhandler(404)
def missing(e):
    return render_template('gone.html'),404
@app.route('/d/<key>',methods=['GET','POST'])
def download(key):
    row=lookup(key)
    if row[4]:
        if request.method!='POST': return redirect('/f/'+key)
        if not check_password_hash(row[4],request.form.get('pw','')):
            return render_template('share.html',key=key,row=row,error=True),403
    with lock:
        current=lookup(key)
        if current[4]!=row[4]: abort(403)
        r=send_file(root/key,as_attachment=True,download_name=current[0],mimetype='application/octet-stream',conditional=False)
        if request.method!='HEAD':
            db.execute("UPDATE files SET hits=hits+1 WHERE id=?",(key,))
            record('down',current[1])
            log('دانلود '+current[0])
        return r
@app.get('/qr/<key>')
def qr(key):
    lookup(key)
    buf=io.BytesIO()
    qrcode.make(url_for('share',key=key,_external=True),image_factory=qrcode.image.svg.SvgPathImage).save(buf)
    return Response(buf.getvalue(),mimetype='image/svg+xml')
@app.get('/export')
def export():
    if not session.get('admin'): abort(403)
    buf=io.StringIO()
    w=csv.writer(buf)
    for t,event in db.execute('SELECT * FROM log ORDER BY rowid DESC'):
        w.writerow([t,"'"+event])
    return Response('\ufeff'+buf.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=events.csv'})
@app.post('/security')
def security():
    if not session.get('admin'): abort(403)
    with lock:
        if not config('otp') and not config('pending'): setval('pending',pyotp.random_base32())
        elif pyotp.TOTP(config('otp') or config('pending')).verify(request.form.get('code','')):
            setval('otp',None if config('otp') else config('pending'))
            setval('pending',None)
            log('تغییر ورود دومرحله‌ای')
        else: abort(403)
    return redirect('/admin#security')

@app.post("/access")
def access():
    if not session.get("admin"): abort(403)
    mode=request.form.get("mode")
    if mode not in ("open","locked"): abort(400)
    if mode=="open" and request.form.get("confirm_public")!="yes":
        return redirect("/admin?access=confirm#settings")
    if mode=="locked":
        password=request.form.get("password","")
        if len(password.strip())<12 or password!=request.form.get("confirm"):
            return redirect("/admin?access=mismatch#settings")
        if check_password_hash((root/"admin").read_text(),password):
            return redirect("/admin?access=same#settings")
        password_hash=generate_password_hash(password)
    with lock:
        if mode=="locked":
            temp=root/"upload.pending"
            temp.write_text(password_hash)
            temp.chmod(0o600)
            temp.replace(root/"upload")
        setval("access_rev",secrets.token_hex(16))
        setval("public",mode=="open")
        log("آپلود عمومی فعال شد" if mode=="open" else "رمز آپلود فعال شد")
    return redirect("/admin?access=saved#settings")

@app.post("/manage")
def manage():
    if not session.get("admin"): abort(403)
    action=request.form["action"]
    key=request.form.get("id")
    with lock:
        cleanup()
        if action=="settings":
            title=request.form["title"].strip()
            theme=request.form["theme"]
            if not title or len(title)>32 or theme not in ("mint","sky","rose"): abort(400)
            for key2 in ("quota","limit"):
                val=request.form.get(key2,type=int)
                if not val or not 1<=val<=(512 if key2=="limit" else 100000): abort(400)
            for k in ("quota","limit"): setval(k,int(request.form[k]))
            for k in ("headline","blocked"): setval(k,request.form[k][:150])
            db.execute("UPDATE settings SET title=?,theme=?",(title,theme))
        elif action=="edit":
            name=request.form["name"].strip()
            cap=request.form.get("cap",type=int)
            duration=request.form.get("duration",type=int)
            if not name or len(name)>180 or any(ord(c)<32 or c in "/\\ " and c!=" " for c in name) or cap is None or not 0<=cap<=100000 or duration not in (0,1,24,168): abort(400)
            if name.split(".")[-1].lower() in config("blocked").lower().split(","): abort(400)
            row=db.execute("SELECT expires FROM files WHERE id=?",(key,)).fetchone()
            if not row: abort(404)
            old=db.execute("SELECT pw FROM policy WHERE id=?",(key,)).fetchone()
            pw=old[0] if old else ""
            if request.form.get("remove"): pw=""
            elif request.form.get("password"): pw=generate_password_hash(request.form["password"])
            end=int(time.time()+duration*3600) if duration else row[0]
            db.execute("UPDATE files SET name=?,expires=? WHERE id=?",(name,end,key))
            db.execute("INSERT OR REPLACE INTO policy VALUES(?,?,?,?)",(key,pw,cap,request.form["note"][:300]))
            log("ویرایش "+name)
            return redirect("/admin#files")
        elif action in ("stop","resume","day","erase"):
            ids=list(set(request.form.getlist("ids")))
            if not 1<=len(ids)<=200: abort(400)
            op={"stop":"enabled=0","resume":"enabled=1","day":"expires=expires+86400","erase":"expires=0"}[action]
            db.execute("UPDATE files SET "+op+" WHERE id IN ("+",".join("?"*len(ids))+")",ids)
            if action=="erase": cleanup()
            log("عملیات گروهی "+action+" "+str(len(ids)))
            return redirect("/admin#files")
        elif action=="delete":
            db.execute("UPDATE files SET expires=0 WHERE id=?",(key,))
            cleanup()
        elif action=="toggle": db.execute("UPDATE files SET enabled=1-enabled WHERE id=?",(key,))
        elif action=="extend": db.execute("UPDATE files SET expires=expires+86400 WHERE id=?",(key,))
        else: abort(400)
        log({"toggle":"تغییر دسترسی","extend":"تمدید","delete":"حذف دستی","settings":"ویرایش تنظیمات"}[action])
    return redirect("/admin#settings" if action=="settings" else "/admin#files")


threading.Thread(target=worker,daemon=True).start()
