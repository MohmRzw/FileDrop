#!/usr/bin/env bash
set -euo pipefail
stage=$(mktemp -d /etc/systemd/system/.filedrop.XXXXXXXX)
trap 'rm -rf -- "$stage"' EXIT
cat >"$stage/filedrop-update.service" <<EOF
[Unit]
Description=FileDrop approved updates
ConditionPathExists=/etc/filedrop/release.pub
[Service]
Type=oneshot
WorkingDirectory=/opt/filedrop
ExecStart=/usr/bin/python3 /opt/filedrop/update_host.py poll
TimeoutStartSec=30min
EOF
cat >"$stage/filedrop-update.timer" <<EOF
[Timer]
OnActiveSec=1min
OnUnitActiveSec=1min
[Install]
WantedBy=timers.target
EOF
for file in filedrop-update.service filedrop-update.timer; do
  chmod 644 "$stage/$file"
  mv -f "$stage/$file" "/etc/systemd/system/$file"
done
systemctl daemon-reload
systemctl enable --now filedrop-update.timer
