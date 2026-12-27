from pathlib import Path
import subprocess as sp, tempfile, time, sqlite3, pexpect, os, re, shutil
# Linux integration test. Run only on a disposable Docker host as root.
# A local certificate replaces ACME and the web listener binds to loopback.
if os.geteuid() != 0 or os.environ.get("FD_CLI_TEST") != "1":
 raise SystemExit("Set FD_CLI_TEST=1 on a disposable Linux test host")
src=Path('filedrop').read_text()
root=Path(tempfile.mkdtemp(prefix='fd-console-',dir='/opt'))
name=root.name
os.chdir(root)
def sh(*args):
 return sp.check_output(args,text=True).strip()
def inspect(fmt):
 return sh('docker','inspect','-f','{{'+fmt+'}}',name)
def say(n):
 print(n,'PASS',flush=True)
def status(expected):
 assert inspect('.State.Status')==expected
def health():
 for _ in range(24):
  if sp.call(['curl','--silent','-f','--cacert','tls/fullchain.pem','--resolve','panel.invalid:29443:127.0.0.1','https://panel.invalid:29443/admin','-o','/dev/null'])==0:return
  time.sleep(.4)
 raise RuntimeError('health')
def action(n,answers=()):
 child.sendline(str(n))
 for prompt,value in answers:
  child.expect_exact(prompt)
  child.sendline(value)
 child.expect_exact('Enter to return to FileDrop')
 text=child.before
 assert 'did not complete' not in text and 'Traceback' not in text,n
 child.sendline('')
 child.expect_exact('Select')
 return text
def flag():
 with sqlite3.connect('data/db') as db:
  return db.execute("select count(*) from config where key in ('otp','pending')").fetchone()[0]
s=src.replace('cd /opt/filedrop','cd '+str(root)).replace('name=filedrop-personal','name='+name).replace('-p "$port:8443"','-p "127.0.0.1:$port:8443"')
s=s[:s.index('cert(){')]+'''cert(){
 if [[ $1 == renew ]]; then echo "TEST RENEW"; return; fi
 [[ $* == *"-d panel.invalid"* ]] || exit 1
 mkdir -p "acme/live/$host"
 openssl req -x509 -newkey rsa:2048 -nodes -keyout "acme/live/$host/privkey.pem" -out "acme/live/$host/fullchain.pem" -subj "/CN=$host" -addext "subjectAltName=DNS:$host" -days 1 2>/dev/null
 export CURL_CA_BUNDLE="$PWD/acme/live/$host/fullchain.pem"
}
'''+s[s.index('apply_tls(){'):]
assert "cd /opt/filedrop" not in s and "name=filedrop-personal" not in s
assert "127.0.0.1:$port:8443" in s and "certbot/certbot" not in s
assert "cd "+str(root) in s and "name="+name in s
Path('cli').write_text(s)
for folder in ['data','tls','acme']:
 Path(folder).mkdir()
 os.chown(folder,14567,14567)
child=pexpect.spawn('bash',['cli'],encoding='utf8',timeout=48,dimensions=(32,80),env=dict(os.environ,TERM='xterm'))
try:
 child.expect_exact('Select')
 child.sendline('x');child.expect_exact('Enter to return');child.sendline('');child.expect_exact('Select')
 child.sendline('');child.expect_exact('Select')
 say('invalid / refresh')
 prompts=[('Admin password [',''),('Upload password [',''),('reveal generated passwords:',''),('when saved:','')]
 action(1,prompts[:1]+prompts[2:]+[('DNS name:','bad'),('DNS name:','PANEL.INVALID'),('port [443]:','80'),('port [443]:','29443'),('Choice >','1')])
 health();say(1)
 child.sendline('1');child.expect_exact('DNS name:');child.sendline('0');child.expect_exact('Select')
 child.sendline('1');child.expect_exact('DNS name:');child.sendline('panel.invalid');child.expect_exact('port [443]:');child.sendline('0');child.expect_exact('Select')
 health();say('back')
 old=Path('data/admin').read_bytes()
 action(2,[('Choice >','1')]+prompts)
 assert Path('data/admin').read_bytes()!=old
 health();say(2)
 assert 'panel.invalid:29443/admin' in action(3);say(3)
 start=inspect('.State.StartedAt')
 action(4,[("Choice >","1")]);health();assert start!=inspect('.State.StartedAt');say(4)
 assert 'TEST RENEW' in action(5);say(5)
 child.sendline('7');child.expect_exact('Choice >');child.sendline('0');child.expect_exact('Select');status('running')
 action(7,[('Choice >','1')]);status('exited');say(7)
 action(6,[("Choice >","1")]);health();status('running');say(6)
 assert 'gunicorn' in action(8).lower();say(8)
 Path('data/probe').write_text('before')
 action(9,[("Choice >","1")]);health();stamp=next(Path('backups').iterdir()).name;say(9)
 child.sendline('10');child.expect_exact('Backup number:');child.sendline('0');child.expect_exact('Select')
 Path('data/probe').write_text('after')
 action(10,[('Backup number:','99'),('Backup number:','1'),('0 Back >','1')]);health()
 assert Path('data/probe').read_text()=='before';say(10)
 assert 'FileDrop data' in action(11);say(11)
 with sqlite3.connect('data/db') as db:
  db.execute("insert into config values ('pending','null')")
  db.execute("insert into config values ('otp','null')")
 assert flag()==2
 action(12,[('Choice >','1')]);health();assert flag()==0;say(12)
 child.sendline('0');child.expect(pexpect.EOF);say(0)
except Exception as err:
 # Never print a pexpect buffer containing temporary passwords.
 print("Failed:", type(err).__name__, flush=True)
 raise SystemExit(1) from None
finally:
 child.close(force=True)
 sp.call(['docker','rm','-f',name],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
 shutil.rmtree(root)
