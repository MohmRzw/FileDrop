#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
echo 'FileDrop v1.0.15  /  Setup'
dir=/opt/filedrop
cli=/usr/local/bin/filedrop
if [[ -f $dir/.owned ]]; then
  if [[ ! -e $dir/active && -f $dir/data/admin && -f $dir/data/upload ]] && grep -Fq 'setup) [[ -f data/admin && -f data/upload ]]' "$cli"; then
    echo 'Resuming network setup with saved passwords.'
    exec "$cli" setup </dev/tty
  fi
  # Only resume an unconfigured install. Never reset existing credentials.
  if [[ ! -e $dir/active && ! -e $dir/data/admin && ! -e $dir/data/upload ]]; then
    if [[ $(sha256sum "$cli" | cut -d' ' -f1) == b9aa0111fee2114189d84e1f81cc40bbc9c26be36e56dea5ad17faa2409bed2f ]]; then
      echo 'Resuming FileDrop 1.0.2 with the new password setup.'
      tmp=$(mktemp -d "$dir/.setup.XXXXXXXX")
      trap 'rm -rf -- "$tmp"' EXIT
      curl -fsSL --retry 3 --connect-timeout 12 --max-time 300 https://raw.githubusercontent.com/MohmRzw/FileDrop/v1.0.15/passwords.py -o "$tmp/passwords.py"
      echo "fd7dfff3dd9aa3127959451a541a2e9dd87b5ae85b2e72e3c5d017b0780e8cbd  $tmp/passwords.py" | sha256sum -c -
      install -m644 "$tmp/passwords.py" "$dir/passwords.py"
      sed 's|docker run --rm -it |setsid -w docker run --rm --log-driver=none -it -v "$PWD/passwords.py:/app/passwords.py:ro" |;s|python app.py$|python passwords.py|' "$cli" >"$tmp/filedrop"
      install -m755 "$tmp/filedrop" "$cli"
      rm -rf -- "$tmp"
      trap - EXIT
    fi
    if grep -q -- '--log-driver=none -it' "$cli"; then exec "$cli" setup </dev/tty; fi
  fi
  exec "$cli" </dev/tty
fi
for path in "$dir" "$cli" /etc/systemd/system/filedrop-renew.{service,timer}; do
  if [[ -e $path || -L $path ]]; then echo "Conflict: $path"; exit 1; fi
done
[[ -d /run/systemd/system ]] && command -v systemctl >/dev/null || { echo 'Requires Linux with systemd'; exit 1; }
exec 3</dev/tty || { echo 'Use an interactive SSH terminal'; exit 1; }
ensure_dependencies() {
  local -a missing=()
  local item answer new_docker=no distro
  for item in docker:docker.io curl:curl tar:tar ss:iproute2 python3:python3 flock:util-linux setsid:util-linux; do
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
echo '[1/4] Checking dependencies'
ensure_dependencies
exec 3<&-
if docker inspect filedrop-personal >/dev/null 2>&1 || docker image inspect filedrop-local:1.0.15 >/dev/null 2>&1; then echo 'Docker name conflict'; exit 1; fi
echo '[2/4] Downloading release and checking files'
umask 077
stage=$(mktemp -d /opt/.filedrop.XXXXXXXX)
trap 'rm -rf -- "$stage"' EXIT
cd "$stage"
curl -fsSL --retry 3 --connect-timeout 12 --max-time 300 https://codeload.github.com/MohmRzw/FileDrop/tar.gz/refs/tags/v1.0.15 -o source.tgz
tar xzf source.tgz --strip-components=1
curl -fsSL --retry 3 --connect-timeout 12 --max-time 90 https://raw.githubusercontent.com/MohmRzw/FileDrop/v1.0.15/SHA256SUMS -o checksums
sha256sum --quiet -c checksums
chmod 755 static templates
chmod 644 requirements.txt app.py passwords.py static/* templates/*
echo '[3/4] Building the Docker image'
docker build -t filedrop-local:1.0.15 .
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
OnActiveSec=10min
OnUnitActiveSec=6h
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now filedrop-renew.timer
touch .owned
echo '[4/4] Passwords and HTTPS'
exec "$cli" setup </dev/tty
