#!/bin/bash
set -eu
case "${1:-}" in
  codex) directories=("$HOME/.agents/skills") ;;
  claude) directories=("$HOME/.claude/skills") ;;
  both) directories=("$HOME/.agents/skills" "$HOME/.claude/skills") ;;
  *) echo "Usage: bash install.sh codex|claude|both" >&2; exit 2 ;;
esac
root=$(cd "$(dirname "$0")" && pwd)
for directory in "${directories[@]}"; do
  mkdir -p "$directory"
  for source in "$root"/skills/*; do
    target="$directory/${source##*/}"
    if [ -e "$target" ] || [ -L "$target" ]; then
      echo "Skipping existing $target"
      continue
    fi
    cp -R "$source" "$target"
    echo "Installed $target"
  done
done
