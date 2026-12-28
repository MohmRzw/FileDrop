#!/usr/bin/env bash
# Isolated filesystem round trip. No Docker daemon or real service.
set -eu
base=$(mktemp -d)
trap 'rm -rf -- "$base"' EXIT
sed "s|^cd /opt/filedrop|cd '$base'|; /^\\[\\[ .EUID == 0/d" filedrop >"$base/cli"
mkdir "$base/data" "$base/bin"
cat >"$base/bin/docker" <<'MOCK'
#!/bin/bash
[[ $1 == inspect ]] || exit 1
if [[ $3 == *owner* ]]; then echo "$PWD"; else echo false; fi
MOCK
chmod +x "$base/bin/docker"
export PATH="$base/bin:$PATH"
printf original >"$base/data/db"
printf example >"$base/data/file"
bash "$base/cli" action 9
sleep 2
printf changed >"$base/data/file"
printf '1\n1\n' | bash "$base/cli" action 10
[[ $(cat "$base/data/file") == example ]]
[[ $(cat "$base"/.restore.*/previous/file) == changed ]]
echo "Snapshot round trip OK"
