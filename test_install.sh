#!/usr/bin/env bash
set -eu
# Extract the real function, substituting only the distribution probe.
source <(sed -n '/^ensure_dependencies() {$/,/^}$/p' install.sh | sed '/^  if ( . \/etc\/os-release/,/^  fi$/c\  split_cli=$split' | sed 's/^    distro=.*/    distro=$os/;s|/var/run/docker.sock|/nonexistent/filedrop-test.sock|')
os=ubuntu
split=no
dpkg-query(){ return 1; }
command(){
  if [[ $2 == docker* || $2 == ss ]]; then [[ $present == yes ]]; else return 0; fi
}
apt-get(){ echo "apt $*"; }
systemctl(){ echo "systemctl $*"; }
docker(){ echo "docker $*" >&2; return "$result"; }
result=0
present=no
out=$(ensure_dependencies 3<<<y)
[[ $out == *"install -y --no-remove docker.io iproute2"* && $out == *"enable --now docker"* ]]
os=debian
split=yes
out=$(ensure_dependencies 3<<<y)
[[ $out == *"docker.io iproute2 docker-cli"* ]]
dpkg-query(){ echo 'install ok installed'; }
out=$(ensure_dependencies 3<<<y)
[[ $out == *"install -y --no-remove docker-cli iproute2"* && $out != *"enable --now docker"* ]]
split=no
if ensure_dependencies 3<<<n; then exit 1; fi
os=fedora
if ensure_dependencies 3<<<y; then exit 1; fi
present=yes
[[ $(ensure_dependencies 2>&1) == "docker info" ]]
result=1
if ensure_dependencies; then exit 1; fi
echo "Dependency checks passed"
