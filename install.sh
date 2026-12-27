#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
dir=/opt/filedrop
cli=/usr/local/bin/filedrop
if [[ -f $dir/.owned ]]; then exec "$cli" </dev/tty; fi
for path in "$dir" "$cli" /etc/systemd/system/filedrop-renew.{service,timer}; do
  if [[ -e $path || -L $path ]]; then echo "Conflict: $path"; exit 1; fi
done
[[ -d /run/systemd/system ]] && command -v systemctl >/dev/null || { echo 'Requires Linux with systemd'; exit 1; }
exec 3</dev/tty || { echo 'Use an interactive SSH terminal'; exit 1; }
ensure_dependencies() {
  local -a missing=()
  local item answer new_docker=no distro
  for item in docker:docker.io curl:curl tar:tar ss:iproute2 python3:python3 flock:util-linux; do
    if ! command -v "${item%:*}" >/dev/null; then
      missing+=("${item#*:}")
      if [[ $item == docker:* ]]; then new_docker=yes; fi
    fi
  done
  if (( ${#missing[@]} )); then
    echo "Missing packages: ${missing[*]}"
    distro=$( . /etc/os-release && echo "${ID:-}" )
    if [[ $distro != ubuntu && $distro != debian ]] || ! command -v apt-get >/dev/null; then
      echo 'Install the missing tools and start Docker Engine, then retry.'; return 1
    fi
    if [[ $new_docker == yes ]]; then
      if command -v dockerd >/dev/null || [[ -S /var/run/docker.sock ]]; then
        echo 'Existing Docker detected. Install its matching CLI and retry.'; return 1
      fi
      echo 'Docker will be enabled on boot and may change firewall rules.'
    fi
    read -r -u 3 -p 'Install these packages using APT? [y/N] ' answer
    case $answer in y|Y|yes|YES) ;; *) echo 'Cancelled'; return 1;; esac
    apt-get update </dev/null
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-remove "${missing[@]}" </dev/null
    if [[ $new_docker == yes ]]; then systemctl enable --now docker; fi
  fi
  docker info >/dev/null || { echo 'Docker Engine unavailable. Check systemctl status docker and your Docker context.'; return 1; }
}
ensure_dependencies
exec 3<&-
if docker inspect filedrop-personal >/dev/null 2>&1 || docker image inspect filedrop-local:1.0.2 >/dev/null 2>&1; then echo 'Docker name conflict'; exit 1; fi
umask 077
stage=$(mktemp -d /opt/.filedrop.XXXXXXXX)
trap 'rm -rf -- "$stage"' EXIT
cd "$stage"
curl -fsSL https://codeload.github.com/MohmRzw/FileDrop/tar.gz/refs/tags/v1.0.2 -o source.tgz
tar xzf source.tgz --strip-components=1
chmod 755 static templates
chmod 644 app.py static/* templates/*
docker build -t filedrop-local:1.0.2 .
mv -T "$stage" "$dir"
trap - EXIT
cd "$dir"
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
