#!/usr/bin/env bash
# Stable entry point. Keep the last line last so a truncated pipe fails closed.
set -euo pipefail

fetch() {
  curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 --connect-timeout 10 --max-time 90 "$@"
}

latest() {
  local url tag
  url=$(fetch -I -o /dev/null -w '%{url_effective}' https://github.com/MohmRzw/FileDrop/releases/latest)
  tag=${url##*/}
  if [[ $url != "https://github.com/MohmRzw/FileDrop/releases/tag/$tag" || ! $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Cannot resolve a stable FileDrop release. Try again later." >&2
    return 1
  fi
  printf '%s\n' "$tag"
}

main() {
  local tag base sum
  for cmd in curl sha256sum awk mktemp; do
    command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }
  done
  printf '\n  FileDrop  /  Latest stable release\n'
  tag=$(latest)
  echo "  Selected $tag"
  base="https://raw.githubusercontent.com/MohmRzw/FileDrop/$tag"
  work=$(mktemp -d)
  trap 'rm -rf -- "$work"' EXIT
  fetch "$base/SHA256SUMS" -o "$work/SHA256SUMS"
  fetch "$base/install.sh" -o "$work/install.sh"
  sum=$(awk '$2=="install.sh" {print $1}' "$work/SHA256SUMS")
  [[ $sum =~ ^[a-f0-9]{64}$ ]] || { echo 'Missing installer checksum'; exit 1; }
  echo "$sum  $work/install.sh" | sha256sum -c --status || { echo 'Installer checksum mismatch'; exit 1; }
  bash -n "$work/install.sh"
  echo "  Installer verified"
  if [[ ${1:-} == --check ]]; then return; fi
  # Enter sudo with a real terminal, not the pipe carrying this script.
  if [[ $EUID == 0 ]]; then
    bash "$work/install.sh" </dev/tty
  else
    command -v sudo >/dev/null || { echo 'Run this command as root or install sudo.'; exit 1; }
    sudo bash "$work/install.sh" </dev/tty
  fi
}
main "$@"
