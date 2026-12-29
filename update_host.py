"""Root-only updater. Only signed releases from a fixed origin can be installed."""
import fcntl, hashlib, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from updates import VERSION, REPO, version, releases, catalog

ROOT=Path('/opt/filedrop')
KEY=Path('/etc/filedrop/release.pub')
NAME='filedrop-personal'
STATE=ROOT/'upgrade'
DATA=ROOT/'data'
JOB=DATA/'update-request.json'

def cmd(*args):
    return subprocess.check_output(args,text=True,timeout=900).strip()

def event(text):
    print(text,flush=True)
    status=STATE/'status'
    status.write_text(text)
    status.chmod(0o644)
    history=STATE/'history'
    lines=history.read_text().splitlines()[-11:] if history.exists() else []
    history.write_text('\n'.join(lines+[time.strftime('%FT%TZ',time.gmtime())+' '+text]))
    history.chmod(0o644)
    with (ROOT/'upgrade.log').open('a') as out:
        print(time.strftime('%FT%T'),text,file=out)

def verify(folder,tag,key):
    version(tag)
    cmd('openssl','dgst','-sha256','-verify',str(key),'-signature',str(folder/'signature'),str(folder/'manifest'))
    manifest=json.loads((folder/'manifest').read_text())
    if manifest['version']!=tag or manifest['repository']!=REPO:
        raise ValueError('Wrong repository or version')
    with (folder/'source').open('rb') as f:
        if hashlib.sha256(f.read()).hexdigest()!=manifest['sha256']:
            raise ValueError('Checksum mismatch')

def build(tag,folder):
    event('Downloading release')
    for name,asset in [('manifest','release.json'),('signature','release.json.sig'),('source','filedrop.tar.gz')]:
        cmd('curl','--proto','=https','--proto-redir','=https','-fsSL','--max-time','180',
            '--max-filesize','67108864','--retry','2','-o',str(folder/name),
            'https://github.com/'+REPO+'/releases/download/'+tag+'/'+asset)
    verify(folder,tag,KEY)
    event('Signature verified')
    return extract(tag,folder)

def extract(tag,folder):
    src=folder/'src'
    src.mkdir()
    cmd('tar','--no-same-owner','-xzf',str(folder/'source'),'-C',str(src))
    if (src/'release.pub').read_bytes()!=KEY.read_bytes():
        raise ValueError('Unexpected key rotation')
    cmd('docker','build','-t','filedrop-local:'+tag[1:],str(src))
    return src

def healthy():
    for _ in range(30):
        try:
            if cmd('docker','exec',NAME,'python','-c',
                   "import ssl,urllib.request as u;print(u.urlopen('https://127.0.0.1:8443/admin',context=ssl._create_unverified_context(),timeout=2).status)")=='200':
                return True
        except subprocess.CalledProcessError:
            pass
        time.sleep(1)
    return False

def atomic_copy(source,target,mode):
    tmp=target.with_name(target.name+'.fd-next')
    shutil.copyfile(source,tmp)
    tmp.chmod(mode)
    os.replace(tmp,target)

def choose(current,requested=None):
    stamp=ROOT/'previous-update'
    if stamp.exists() and stamp.read_text().isdigit():
        snap=ROOT/'backups'/('update-'+stamp.read_text())
        if (snap/'data').is_dir(): print('Local snapshot:',snap.name,' | filedrop rollback')
    rows=catalog()
    for i,row in enumerate(rows,1):
        tag=row['tag_name']
        status='Installed' if tag==current else 'Snapshot only' if version(tag)<version(current) else 'Verify before install'
        print(f"{i:2}. {tag:16} {row['published_at'][:10]}  {status}")
    value=requested if requested is not None else input('Release number or tag (0 back): ').strip()
    if value in ('0',''):return
    if value.isascii() and value.isdigit() and len(value)<4 and 1<=int(value)<=len(rows):
        value=rows[int(value)-1]['tag_name']
    if value==current:print('Already installed');return
    if not any(r['tag_name']==value for r in rows):raise ValueError('Unknown release')
    if version(value)<version(current):raise ValueError('Use a compatible snapshot with filedrop rollback')
    if version(value)[:2]!=version(current)[:2]:raise ValueError('Review the migration guide before changing release series')
    return value

def recover():
    journal=ROOT/'deploying'
    if not journal.exists():return
    stamp=journal.read_text()
    if not stamp.isdigit():raise RuntimeError('Invalid recovery marker')
    snap=ROOT/'backups'/('update-'+stamp)
    old='filedrop-before-'+stamp
    names=set(cmd('docker','ps','-a','--filter','label=filedrop.owner='+str(ROOT),'--format','{{.Names}}').splitlines())
    if old in names:
        if NAME in names:
            cmd('docker','rm','-f',NAME)
        if (snap/'data').is_dir():
            if DATA.exists():DATA.rename(snap/'interrupted')
            (snap/'data').rename(DATA)
        if not (DATA/'db').exists():raise RuntimeError('Snapshot recovery needed')
        cmd('docker','rename',old,NAME)
    elif NAME not in names:
        raise RuntimeError('Missing managed container')
    atomic_copy(snap/'filedrop',Path('/usr/local/bin/filedrop'),0o755)
    for file in ('updates.py','update_host.py'):
        if (snap/file).exists():atomic_copy(snap/file,ROOT/file,0o644)
    cmd('docker','start',NAME)
    if not healthy():raise RuntimeError('Check recovered service')
    (STATE/'drain').unlink(missing_ok=True)
    journal.unlink()
    event('Recovered interrupted upgrade')

def deploy(tag,src):
    info=json.loads(cmd('docker','inspect',NAME))[0]
    if info['Config']['Labels'].get('filedrop.owner')!=str(ROOT) or not info['State']['Running']:
        raise RuntimeError('Container mismatch')
    binding=info['HostConfig']['PortBindings']['8443/tcp'][0]
    port=binding['HostPort']
    bind=binding['HostIp']
    if bind:
        import ipaddress
        addr=ipaddress.ip_address(bind)
        bind=(str(addr) if addr.version==4 else '['+str(addr)+']')+':'
    if not port.isdigit():raise ValueError()
    if shutil.disk_usage(ROOT).free<int(cmd('du','-sb','data').split()[0])+2**30:
        raise RuntimeError('Not enough room for backup')
    stamp=str(time.time_ns())
    snapshot=ROOT/'backups'/('update-'+stamp)
    snapshot.mkdir(parents=True,mode=0o700)
    previous='filedrop-before-'+stamp
    cli=Path('/usr/local/bin/filedrop')
    shutil.copy2(cli,snapshot/'filedrop')
    for filename in ('updates.py','update_host.py'):
        if (ROOT/filename).exists():shutil.copy2(ROOT/filename,snapshot/filename)
    marker=ROOT/'deploying.tmp'
    marker.write_text(stamp)
    os.replace(marker,ROOT/'deploying')
    event('Backing up')
    cmd('docker','stop','-t','90',NAME)
    renamed=False
    try:
        cmd('cp','-a','data',str(snapshot/'data'))
        cmd('docker','rename',NAME,previous)
        renamed=True
        event('Starting '+tag)
        cmd('docker','run','-d','--name',NAME,'--label','filedrop.owner='+str(ROOT),
            '--restart','unless-stopped','--read-only','--pids-limit','128','--memory','768m',
            '--cpus','1','--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=64m','--cap-drop','ALL',
            '--security-opt','no-new-privileges','-p',bind+port+':8443','-v',str(DATA)+':/data',
            '-v',str(ROOT/'tls')+':/tls:ro','-v',str(STATE)+':/run/filedrop-update:ro',
            'filedrop-local:'+tag[1:])
        if not healthy():raise RuntimeError('Health check failed')
        if cmd('docker','exec',NAME,'python','-c','import updates;print("v"+updates.VERSION)')!=tag:
            raise RuntimeError('Wrong version after installation')
        atomic_copy(src/'filedrop',cli,0o755)
        for filename in ('updates.py','update_host.py'):
            atomic_copy(src/filename,ROOT/filename,0o644)
        (ROOT/'previous-update').write_text(stamp)
        event('Installed '+tag)
        (ROOT/'deploying').unlink()
    except Exception:
        if renamed:
            subprocess.run(['docker','rm','-f',NAME],check=False)
            DATA.rename(snapshot/'failed')
            (snapshot/'data').rename(DATA)
            cmd('docker','rename',previous,NAME)
            shutil.copy2(snapshot/'filedrop',cli)
            for filename in ('updates.py','update_host.py'):
                if (snapshot/filename).exists():shutil.copy2(snapshot/filename,ROOT/filename)
        cmd('docker','start',NAME)
        event('Restored previous version')
        (ROOT/'deploying').unlink()
        raise

def pending():
    # Read untrusted data only as the container user.
    code="""import sqlite3,json,pathlib
p=pathlib.Path('/data/update-request.json')
db=sqlite3.connect('file:/data/db?mode=ro',uri=True)
print(json.dumps([json.loads(p.read_bytes()[:512]) if p.exists() and not p.is_symlink() else None,
 db.execute('select count(*) from transfers').fetchone()[0] or len(list(p.parent.glob('*.part')))]))"""
    return json.loads(cmd('docker','exec','-u','14567',NAME,'python','-c',code))

def resume_rollback(stamp):
    if not stamp.isdigit():raise ValueError('Invalid rollback marker')
    snap=ROOT/'backups'/('update-'+stamp)
    old='filedrop-before-'+stamp
    later='filedrop-after-'+stamp
    journal=ROOT/'restoring'
    names=set(cmd('docker','ps','-a','--filter','label=filedrop.owner='+str(ROOT),'--format','{{.Names}}').splitlines())
    if not journal.exists():
        if not {old,NAME}<=names or later in names or not (snap/'data/db').is_file():
            raise RuntimeError('No compatible recovery point')
        tmp=ROOT/'restoring.tmp'
        tmp.write_text(stamp)
        os.replace(tmp,journal)
    if later not in names:
        if not {old,NAME}<=names:raise RuntimeError('Check container ownership')
        cmd('docker','stop',NAME)
        cmd('docker','rename',NAME,later)
    if not (snap/'after').exists():
        DATA.rename(snap/'after')
    if not DATA.exists():(snap/'data').rename(DATA)
    if not (DATA/'db').is_file():raise RuntimeError('Missing database')
    if old in names:cmd('docker','rename',old,NAME)
    atomic_copy(snap/'filedrop',Path('/usr/local/bin/filedrop'),0o755)
    for filename in ('updates.py','update_host.py'):
        if (snap/filename).exists():atomic_copy(snap/filename,ROOT/filename,0o644)
    cmd('docker','start',NAME)
    if not healthy():raise RuntimeError('Check restored service')
    event('Manual rollback')
    (STATE/'drain').unlink(missing_ok=True)
    journal.unlink()

def main():
    if len(sys.argv)>2 and sys.argv[1] in ('migrate','migrate-approved'):
        sys.argv[2]=str(Path(sys.argv[2]).resolve())
    os.umask(0o022)
    os.chdir(ROOT)
    STATE.mkdir(exist_ok=True)
    STATE.chmod(0o755)
    lock=open('.lock','a')
    action=sys.argv[1]
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        if action=='poll':return
        raise SystemExit('FileDrop is busy. Please retry shortly.')
    if (ROOT/'restoring').exists():
        resume_rollback((ROOT/'restoring').read_text())
        return
    if (ROOT/'deploying').exists():
        recover()
        return
    if action=='poll':
        (STATE/'drain').unlink(missing_ok=True)
        if not (ROOT/'active').is_file() or not KEY.exists():return
        running=subprocess.run(['docker','inspect','-f','{{.State.Running}}',NAME],
                               capture_output=True,text=True,timeout=20)
        if running.returncode or running.stdout.strip()!='true':return
    if action in ('migrate','migrate-approved'):
        bundle=Path(sys.argv[2]).resolve()
        if cmd('docker','inspect','-f','{{.Config.Image}}',NAME)!='filedrop-local:1.0.15':
            raise RuntimeError('Expected version 1.0.15')
        if any(DATA.glob('*.part')):raise RuntimeError('Wait for uploads to finish')
        if action=='migrate' and input('Back up and upgrade 1.0.15? Type UPGRADE: ')!='UPGRADE':return
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            folder=Path(tmp)
            for name,asset in [('manifest','release.json'),('signature','release.json.sig'),('source','filedrop.tar.gz')]:
                shutil.copyfile(bundle/asset,folder/name)
            verify(folder,'v'+VERSION,KEY)
            src=extract('v'+VERSION,folder)
            if any(DATA.glob('*.part')):raise RuntimeError('Wait for uploads to finish')
            deploy('v'+VERSION,src)
        return
    if action=='history':
        print((ROOT/'upgrade.log').read_text()[-4000:] if (ROOT/'upgrade.log').exists() else 'No updates')
        return
    if action=='rollback':
        stamp=(ROOT/'previous-update').read_text()
        if not stamp.isdigit():raise ValueError()
        snap=ROOT/'backups'/('update-'+stamp)
        if not (snap/'data').is_dir() or pending()[1]:raise RuntimeError('Busy or missing snapshot')
        if input('Restore snapshot? Later data will be archived. Type RESTORE: ')!='RESTORE':return
        if pending()[1]:raise RuntimeError('Transfers started. Try again later')
        if JOB.exists():raise RuntimeError('Cancel the scheduled update before restoring')
        (STATE/'drain').touch()
        try:
            if pending()[1]:raise RuntimeError('Wait for transfers')
            resume_rollback(stamp)
        finally:
            if not (ROOT/'restoring').exists():(STATE/'drain').unlink(missing_ok=True)
        return
    if action=='poll' and cmd('docker','inspect','-f','{{.Config.Image}}',NAME)=='filedrop-local:1.0.15':return
    current=cmd('docker','exec',NAME,'python','-c','import updates;print("v"+updates.VERSION)')
    if action=='approved':
        tag=choose(current,sys.argv[2])
        if not tag:return
    elif action in ('versions','select'):
        tag=choose(current,None if action=='versions' else sys.argv[2])
        if not tag:return
        action='install'
    else:
        tag=None
    if action=='poll':
        if not KEY.exists():return
        (STATE/'ready').touch()
        (STATE/'ready').chmod(0o644)
        job,busy=pending()
        if not job or time.time()<job['after']:return
        if busy:
            if not (STATE/'status').exists() or (STATE/'status').read_text()!='Waiting for transfers':
                event('Waiting for transfers')
            return
    try:
        release=releases(current)
    except Exception:
        if action=='poll': event('Release check failed')
        raise
    (STATE/'latest').write_text(release['latest']+'\n')
    tag=tag or release['latest']
    if action in ('check','notes'):
        print(current,'→',tag)
        if action=='notes':print(''.join(c for c in release['notes'] if c.isprintable() or c=='\n'))
        return
    if action not in ('poll','install','approved') or not KEY.exists():raise RuntimeError('Missing release public key')
    if action=='poll' and (tag!=job['tag'] or version(tag)<=version(current) or version(tag)[:2]!=version(current)[:2]):
        if pending()[0]==job:
            JOB.unlink(missing_ok=True)
            event('Release changed. Confirm again')
        return
    if version(tag)<=version(current):
        print('No newer stable release')
        return
    if action in ('install','approved') and JOB.exists():raise RuntimeError('Cancel the scheduled web update first')
    if action=='install':
        if version(tag)[:2]!=version(current)[:2]:raise ValueError('Review migration guide for a new release series')
        if pending()[1]:raise RuntimeError('Finish or cancel pending transfers first')
        print(current,'->',tag,'| Free:',round(shutil.disk_usage(ROOT).free/2**30,2),'GiB')
        print('A snapshot will be created. Existing files and settings are preserved.')
        if input('Install '+tag+'? [y/N] ').lower()!='y':return
        if Path('/run/systemd/system').exists():
            unit='filedrop-deploy-'+str(time.time_ns())
            fcntl.flock(lock,fcntl.LOCK_UN)
            print('Follow progress: journalctl -fu '+unit,flush=True)
            subprocess.run(['systemd-run','--unit='+unit,'--collect','--wait','--working-directory='+str(ROOT),
                            '/usr/bin/python3',str(ROOT/'update_host.py'),'approved',tag],check=True)
            return
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        try:
            src=build(tag,Path(folder))
        except Exception:
            event('Preparation failed')
            raise
        last,busy=pending()
        if busy or action=='poll' and last!=job:return
        (STATE/'drain').touch()
        try:
            last,busy=pending()
            if busy or action=='poll' and last!=job:return
            JOB.unlink(missing_ok=True)
            try:
                deploy(tag,src)
            except Exception:
                if (STATE/'status').read_text()!='Restored previous version':
                    event('Install failed')
                raise
        finally:
            (STATE/'drain').unlink(missing_ok=True)

if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,EOFError) as exc:
        print('FileDrop:',str(exc)[:200] if isinstance(exc,(ValueError,RuntimeError)) else type(exc).__name__,file=sys.stderr)
        sys.exit(1)
