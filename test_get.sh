#!/usr/bin/env bash
set -euo pipefail
# Exercise the bootstrapper without starting Docker or touching /opt.
source <(sed '$d' get.sh)
tag_url=https://github.com/MohmRzw/FileDrop/releases/tag/v1.0.11
bad=no
fetch() {
  if [[ $1 == -I ]]; then printf '%s' "$tag_url"; return; fi
  cp "${1##*/}" "$3"
  if [[ $bad == yes && $1 == */install.sh ]]; then echo '# changed' >> "$3"; fi
}
( main --check )
bad=yes
if ( set -e; main --check ); then exit 1; fi
tag_url+=-rc1
if latest; then exit 1; fi
echo 'Bootstrap checks passed'
