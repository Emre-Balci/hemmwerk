#!/usr/bin/env bash
# Installs the tools of defaults/frozen_build.txt on Ubuntu 26.04: a CI runner, WSL or a container.
# check_flags.py then compares the versions, so an update in the package archive cannot slip in.
set -euo pipefail

# llvm-21 contains llvm-symbolizer, which gives the sanitizer reports their source lines.
missing=()
for package in g++-15 clang-21 clang-tidy-21 libclang-rt-21-dev llvm-21 git python3; do
    dpkg-query -W -f '${Status}' "$package" 2> /dev/null | grep -q 'ok installed' || missing+=("$package")
done
command -v cmake > /dev/null || missing+=(cmake)
command -v ninja > /dev/null || missing+=(ninja-build)

# A GitHub runner has everything. Then the gate does not have to wait for a package server.
if [ "${#missing[@]}" -eq 0 ]; then
    echo "every tool is already installed"
    exit 0
fi

apt_get() {
    local root=()
    if [ "$(id -u)" -ne 0 ]; then root=(sudo); fi
    # A server that does not answer costs half a minute, not the whole job.
    "${root[@]}" apt-get -o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 "$@"
}

apt_get update
apt_get install -y --no-install-recommends "${missing[@]}"
