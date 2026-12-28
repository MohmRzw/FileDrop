"""Functional checks on a disposable local FileDrop store."""
import os, tempfile, subprocess, sys
from pathlib import Path
from werkzeug.security import generate_password_hash
import pyotp

with tempfile.TemporaryDirectory() as temp:
    os.environ["STORE"]=temp
    root=Path(temp)
    for name in ("admin","upload"):
        (root/name).write_text(generate_password_hash(name+"-temporary"))
    import app
    app.app.testing=True
    def client():
        c=app.app.test_client()
        response=c.get("/")
        assert response.headers["X-Frame-Options"]=="DENY"
        assert "no-store" in response.headers["Cache-Control"]
        assert all(x in response.headers["Set-Cookie"] for x in ("HttpOnly","Secure","SameSite=Strict"))
        return c
    def post(c,url,**data):
        c.get("/")
        with c.session_transaction() as session:
            token=session["csrf"]
        return c.post(url,data=data,headers={"X-CSRF":token})
    admin=client()
    visitor=client()
    assert post(admin,"/admin",password="admin-temporary").status_code==302
    assert post(visitor,"/",password="upload-temporary").status_code==302
    assert post(admin,"/access",mode="open").status_code==302
    assert not app.config("public")
    new="new-temporary-pass"
    post(admin,"/access",mode="locked",password=new,confirm=new)
    assert post(visitor,"/upload?hours=1&name=sample.txt",file="demo").status_code==403
    assert post(visitor,"/",password=new).status_code==302
    assert post(visitor,"/upload?hours=1&name=sample.txt",file="demo").status_code==200
    post(admin,"/security")
    secret=app.config("pending")
    post(admin,"/security",code=pyotp.TOTP(secret).now())
    assert app.config("otp")==secret
    second=client()
    post(second,"/admin",password="admin-temporary")
    assert second.get("/export").status_code==403
    assert post(second,"/admin",password="admin-temporary",code=pyotp.TOTP(secret).now()).status_code==302
    assert second.get("/export").status_code==200
    post(second,"/logout")
    assert second.get("/export").status_code==403
    app.db.close()
print("Session, access confirmation, TOTP and logout passed")

with tempfile.TemporaryDirectory() as temp:
    import sqlite3
    with sqlite3.connect(Path(temp)/"db") as db:
        db.execute("CREATE TABLE config(key TEXT PRIMARY KEY,value TEXT)")
        db.execute("INSERT INTO config VALUES('public','true')")
    script="""
import runpy
from unittest.mock import patch
with patch('passwords.getpass',side_effect=['','']),patch('builtins.input',return_value=''):
    runpy.run_path('app.py',run_name='__main__')
"""
    subprocess.run([sys.executable,"-c",script],env=dict(os.environ,STORE=temp),check=True,stdout=subprocess.DEVNULL)
    assert db.execute("SELECT value FROM config WHERE key='public'").fetchone()==("false",)
    db.close()
print("Interrupted database setup passed")

probe=Path("filedrop").read_text().split("if kind=$(python3 -")[1].split("\n",1)[1].split("\nPY")[0]
for value,kind in [("panel.example.org","dns"),("8.8.8.8","ip"),("localhost",""),("127.0.0.1","")]:
    r=subprocess.run([sys.executable,"-",value],input=probe,text=True,capture_output=True)
    assert r.stdout.strip()==kind and (r.returncode==0)==bool(kind)
print("Offline host classification passed")
