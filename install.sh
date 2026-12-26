#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
dir=/opt/filedrop
cli=/usr/local/bin/filedrop
if [[ -f $dir/.owned ]]; then exec "$cli" </dev/tty; fi
for path in "$dir" "$cli" /etc/systemd/system/filedrop-renew.{service,timer}; do
  if [[ -e $path || -L $path ]]; then echo "Conflict: $path"; exit 1; fi
done
for cmd in docker curl tar ss systemctl python3 flock; do command -v "$cmd" >/dev/null || { echo "Missing $cmd"; exit 1; }; done
docker info >/dev/null
if docker inspect filedrop-personal >/dev/null 2>&1 || docker image inspect filedrop-local:1.0.0 >/dev/null 2>&1; then echo 'Docker name conflict'; exit 1; fi
umask 077
mkdir "$dir"
cd "$dir"
curl -fsSL https://codeload.github.com/MohmRzw/FileDrop/tar.gz/refs/tags/v1.0.0 -o source.tgz
tar xzf source.tgz --strip-components=1
chmod 755 static templates
chmod 644 app.py static/* templates/*
docker build -t filedrop-local:1.0.0 .
mkdir data tls acme
chown 14567:14567 data tls
install -m755 filedrop "$cli"
cat >/etc/systemd/system/filedrop-renew.service <<EOF
[Unit]
Description=FileDrop TLS renewal
After=docker.service
[Service]
Type=oneshot
ExecStart=$cli renew
EOF
cat >/etc/systemd/system/filedrop-renew.timer <<EOF
[Timer]
OnBootSec=10min
OnUnitActiveSec=6h
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now filedrop-renew.timer
touch .owned
exec "$cli" setup </dev/tty
