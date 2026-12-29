import json, hashlib, subprocess, tempfile
from pathlib import Path
from update_host import verify
from updates import REPO,version
assert version('v1.10.0')>version('v1.9.9')
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    def run(*cmd):
        subprocess.run(['openssl',*cmd],cwd=p,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    run('genpkey','-algorithm','RSA','-pkeyopt','rsa_keygen_bits:2048','-out','private')
    run('pkey','-in','private','-pubout','-out','public')
    (p/'source').write_bytes(b'fixture')
    (p/'manifest').write_text(json.dumps(dict(repository=REPO,version='v1.1.1',sha256=hashlib.sha256(b'fixture').hexdigest())))
    run('dgst','-sha256','-sign','private','-out','signature','manifest')
    verify(p,'v1.1.1',p/'public')
    for n in ['source','manifest']:
        (p/n).write_bytes(b'broken')
        try:verify(p,'v1.1.1',p/'public')
        except (ValueError,subprocess.CalledProcessError): pass
        else: raise AssertionError('Accepted invalid source')
    print('Verified signature, rejected altered source and manifest')
