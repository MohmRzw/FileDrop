"""Run python checksums.py --write before tagging a FileDrop release."""
import argparse
import hashlib
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--write", action="store_true")
args = parser.parse_args()
paths = ["setup-update.sh","upgrade-local.sh","release.pub", "install.sh", "Dockerfile", "requirements.txt", ".dockerignore", "app.py", "transfers.py", "updates.py", "update_host.py", "passwords.py", "filedrop"]
paths += sorted(p.as_posix() for folder in ("static", "templates")
                for p in Path(folder).rglob("*") if p.is_file())
data = "".join(f"{hashlib.sha256(Path(p).read_bytes()).hexdigest()}  {p}\n"
               for p in paths).encode()
manifest = Path("SHA256SUMS")
if args.write:
    manifest.write_bytes(data)
elif manifest.read_bytes() != data:
    raise SystemExit("Review changes and run python checksums.py --write")
