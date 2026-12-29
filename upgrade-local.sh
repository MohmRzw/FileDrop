#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
bundle=$(realpath "${1:?Pass the directory with the signed release files}")
cd "$(dirname "$0")"
[[ -f /opt/filedrop/.owned ]] || { echo "No managed installation";exit 1; }
for unit in /etc/systemd/system/filedrop-update.{service,timer}; do
 if [[ -e "$unit" ]]; then
   [[ -f /opt/filedrop/update_host.py && -f /opt/filedrop/.migration-worker ]] || { echo "Update unit already exists";exit 1; }
   sed -n "/^cat >.*$(basename "$unit").*<<EOF/,/^EOF$/p" setup-update.sh | sed '1d;$d' | cmp -s - "$unit" || exit 1
 fi
done
if [[ -e /etc/filedrop/release.pub ]]; then
 cmp -s release.pub /etc/filedrop/release.pub || exit 1
else
 install -D -m644 release.pub /etc/filedrop/release.pub
fi
root=/opt/filedrop
[[ $(docker inspect -f '{{.Config.Image}}' filedrop-personal) == filedrop-local:1.0.15 ]] || exit 1
read -rp 'Back up and upgrade 1.0.15? Type UPGRADE: ' answer
[[ $answer == UPGRADE ]] || exit 0
(
  flock -n 9 || { echo 'FileDrop is busy'; exit 1; }
  [[ ! -e $root/deploying && ! -e $root/restoring ]] || { echo 'Recovery pending'; exit 1; }
  install -d -m755 "$root/upgrade"
  for item in updates.py update_host.py; do
    install -m644 "$item" "$root/$item.next"
    mv -f "$root/$item.next" "$root/$item"
  done
  touch "$root/.migration-worker"
  bash setup-update.sh
  cache=$(mktemp -d "$root/migration.XXXXXXXX")
  cp "$bundle"/{release.json,release.json.sig,filedrop.tar.gz} "$cache/"
  flock -u 9
  if [[ -d /run/systemd/system ]]; then
    systemd-run --collect --wait --unit="filedrop-migrate-${cache##*.}" --working-directory="$root" /usr/bin/python3 "$root/update_host.py" migrate-approved "$cache"
  else
    python3 "$root/update_host.py" migrate-approved "$cache"
  fi
  [[ $(docker inspect -f '{{.Config.Image}}' filedrop-personal) == filedrop-local:1.1.0 ]]
  rm -f -- "$cache"/{release.json,release.json.sig,filedrop.tar.gz}
  rmdir "$cache"
) 9>"$root/.lock"
