#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
name=telegram-native-voice
home=${HERMES_HOME:-$HOME/.hermes}
case "$#:${1-}" in
  0:) command -v hermes >/dev/null ;;
  1:--copy-only|1:--update) ;;
  *) exit 2 ;;
esac
umask 077
mkdir -p -- "$home/plugins"
dest="$home/plugins/$name"
if [[ ${1-} == --update ]]; then
  [[ -d $dest && ! -L $dest && ! -L $dest/__init__.py && ! -L $dest/plugin.yaml ]] || exit 1
  (cd "$dest" && sha256sum --status -c - <<'PRE_CREDIT' || sha256sum --status -c - <<'V11' || sha256sum -c - <<'SUM'
6750001d14ded328bd16496e8974193ece973e19bcac238b72e11ba6d5389e96  __init__.py
4a0673fb7134b8f7fcd49c5fc69cb519235a1a8efa26175e8a1fe58414cdcf0a  plugin.yaml
PRE_CREDIT
927a13e4cc0f1896b77777cce4f5036da1dc912389c38be7e992a2addfca9b19  __init__.py
ffbefda0800544e2e674784581d711319a10e23dcac0ed997f62da9b79c2ceef  plugin.yaml
V11
e848ae434d674cd5c5882abee430d96fc039cd9c791d29f29b50aeaa2b4978bb  __init__.py
3c6480a3ecca54a05e0b139d4d91e565d1bd8481dcb891bd98f33e97eaa562b2  plugin.yaml
SUM
  )
  backup=$(mktemp -d "$home/voice-backup.XXXXXXXX")
  cp -- "$dest/__init__.py" "$dest/plugin.yaml" "$backup/"
  printf 'Backup: %s\n' "$backup"
else
  mkdir -- "$dest"
fi
install -m 600 __init__.py plugin.yaml "$dest/"
if (( $# == 0 )); then
  hermes plugins enable "$name"
  printf 'Restart the Hermes gateway to load %s.\n' "$name"
fi