"""Offline packaging only. No GitHub writes. Run from a clean, reviewed Git checkout."""
import argparse, sys
import hashlib
import json
from pathlib import Path
import subprocess
from updates import VERSION, REPO

def run(*args):
    subprocess.run(args,check=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--sign-key',type=Path,help='External RSA PEM private key')
    args=parser.parse_args()
    if subprocess.check_output(['git','status','--porcelain']):
        raise SystemExit('Commit reviewed changes before packaging.')
    if args.sign_key and args.sign_key.resolve().is_relative_to(Path.cwd().resolve()):
        raise SystemExit('Keep signing keys outside the working tree.')
    run(sys.executable,'checksums.py')
    out=args.directory.resolve()
    out.mkdir(parents=True,exist_ok=False)
    source=out/'filedrop.tar.gz'
    run('git','archive','--format=tar.gz','-o',str(source),'HEAD')
    manifest=out/'release.json'
    manifest.write_text(json.dumps(dict(version='v'+VERSION,repository=REPO,
        sha256=hashlib.sha256(source.read_bytes()).hexdigest()),sort_keys=True),encoding='utf8')
    if args.sign_key:
        run('openssl','dgst','-sha256','-sign',str(args.sign_key),'-out',str(out/'release.json.sig'),str(manifest))
    else:
        print('Unsigned development package. The worker will not accept it.')

if __name__=='__main__':
    main()
