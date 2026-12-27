#!/usr/bin/env bash
set -euo pipefail
base=$(mktemp -d)
trap 'rm -rf -- "$base"' EXIT
mkdir "$base/bin"
sed "s|^cd /opt/filedrop|cd '$base'|; /^\[\[ .EUID == 0/d" filedrop >"$base/cli"
cat >"$base/bin/docker" <<'MOCK'
#!/bin/bash
if [[ $1 == inspect ]]; then echo 'running 9443'; else exit 1; fi
MOCK
printf '#!/bin/bash\necho active\n' >"$base/bin/systemctl"
chmod +x "$base/bin/"*
export PATH="$base/bin:$PATH"
echo example.test > "$base/active"
out=$(printf 'bogus\n\nr\n07\nn\n03\n\n0\n' | bash "$base/cli")
grep -q 'Choose 0 to 12' <<<"$out"
grep -q 'Stop FileDrop' <<<"$out"
grep -q 'https://example.test:9443/admin' <<<"$out"
! grep -q 'Action did not complete' <<<"$out" || exit 1
echo 'Navigation, status and cancellation OK'
