#!/bin/sh
# Link every Agent00 skill into the skill folders this machine has.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$HOME/.claude/skills"
for target in "$HOME/.claude/skills" "$HOME/.codex/skills"; do
  [ -d "$target" ] || continue
  for skill in "$HERE"/skills/*/; do
    name="$(basename "$skill")"
    ln -sfn "${skill%/}" "$target/$name"
    echo "linked $name -> $target"
  done
done
