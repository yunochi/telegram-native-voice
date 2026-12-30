#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
name=telegram-native-voice
home=${HERMES_HOME:-$HOME/.hermes}
dest="$home/plugins/$name"
umask 077
files=(__init__.py plugin.yaml)
case "$#:${1-}" in
  0:) command -v hermes >/dev/null ;;
  1:--copy-only|1:--update) ;;
  *) printf 'Usage: bash install.sh [--copy-only|--update]\n' >&2; exit 2 ;;
esac
if [[ ${1-} == --update ]]; then
  [[ -d $dest && ! -L $dest ]] || { printf 'Not installed: %s\n' "$dest" >&2; exit 1; }
  for f in "${files[@]}"; do
    [[ -f $dest/$f && ! -L $dest/$f ]] || { printf 'Missing or unsafe: %s\n' "$f" >&2; exit 1; }
  done
else
  mkdir -p -- "$home/plugins"
  mkdir -- "$dest"
fi
install -m 600 "${files[@]}" "$dest/"
if (( $# == 0 )); then
  hermes plugins enable "$name"
fi
if [[ ${1-} != --copy-only ]]; then
  printf 'Restart the Hermes gateway to load %s.\n' "$name"
fi