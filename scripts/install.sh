#!/usr/bin/env bash
# Install local-offload for every coding agent found on this machine.
#   scripts/install.sh              install CLIs, link skill, add rules blocks
#   scripts/install.sh --uninstall  remove all of it (backups are kept)
# Safe to run again: blocks are replaced, not duplicated. Every touched file is backed up first.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
BACKUP="${LOCAL_OFFLOAD_BACKUP_DIR:-$HOME/local-offload-backups}/$(date +%Y%m%d-%H%M%S)"
START="<!-- local-offload start -->"
END="<!-- local-offload end -->"
MODE="${1:-install}"

backup() { # backup FILE
  [ -e "$1" ] || return 0
  local dest="$BACKUP${1#$HOME}"
  mkdir -p "$(dirname "$dest")"; cp -p "$1" "$dest"
}

strip_block() { # strip_block FILE [START END]
  [ -f "$1" ] || return 0
  python3 - "$1" "${2:-$START}" "${3:-$END}" <<'PY'
import re, sys
p, a, b = sys.argv[1:]
s = open(p).read()
s2 = re.sub(r"\n*" + re.escape(a) + r".*?" + re.escape(b) + r"\n?", "\n", s, flags=re.S)
if s2 != s:
    open(p, "w").write(s2.rstrip("\n") + "\n" if s2.strip() else "")
PY
}

rules() { sed -n '/<!-- rules:start -->/,/<!-- rules:end -->/p' "$REPO/AGENTS.md" | sed '1d;$d'; }

add_block() { # add_block FILE
  local f="$1"
  backup "$f"; mkdir -p "$(dirname "$f")"; touch "$f"
  strip_block "$f"
  { [ -s "$f" ] && echo
    echo "$START"
    echo "## local-offload (installed from $REPO)"
    rules
    echo "$END"; } >> "$f"
  echo "  rules block: $f"
}

# Agents: global instructions file, written only if the agent's folder exists.
targets() {
  [ -d "$HOME/.claude" ] && echo "$HOME/.claude/CLAUDE.md"
  [ -d "$HOME/.codex" ]  && echo "$HOME/.codex/AGENTS.md"
  [ -d "$HOME/.gemini" ] && echo "$HOME/.gemini/GEMINI.md"
  return 0
}

if [ "$MODE" = "--uninstall" ]; then
  echo "Uninstalling local-offload (backup: $BACKUP)"
  for f in $(targets); do backup "$f"; strip_block "$f"; echo "  block removed: $f"; done
  backup "$HOME/.zprofile"; strip_block "$HOME/.zprofile" "# local-offload start" "# local-offload end"; echo "  PATH block removed: $HOME/.zprofile"
  if [ -L "$HOME/.claude/skills/local-offload" ]; then rm "$HOME/.claude/skills/local-offload"; echo "  skill link removed"; fi
  command -v uv >/dev/null && uv tool uninstall local-offload >/dev/null 2>&1 && echo "  CLIs removed" || true
  exit 0
fi

echo "Installing local-offload (backup: $BACKUP)"
if [ -n "${LOCAL_OFFLOAD_SKIP_CLI:-}" ]; then
  :
elif command -v uv >/dev/null; then
  uv tool install --force -e "$REPO[page]" >/dev/null
elif command -v pipx >/dev/null; then
  pipx install --force -e "$REPO[page]" >/dev/null
else
  echo "Need uv or pipx." >&2; exit 2
fi
echo "  CLIs: wait-until, verify-page"

# Login shells that skip ~/.zshrc (zsh -l -c, used by some agents) read ~/.zprofile.
PSTART="# local-offload start"; PEND="# local-offload end"
backup "$HOME/.zprofile"; touch "$HOME/.zprofile"; strip_block "$HOME/.zprofile" "$PSTART" "$PEND"
printf '%s\n%s\n%s\n' "$PSTART" 'case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac' "$PEND" >> "$HOME/.zprofile"
echo "  PATH block: $HOME/.zprofile"

# Make sure ~/.local/bin is on PATH for interactive zsh and bash shells.
for rc in "$HOME/.zshrc" "$HOME/.bashrc"; do
  [ -f "$rc" ] || continue
  grep -q '\.local/bin' "$rc" || { backup "$rc"; echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$rc"; echo "  PATH added: $rc"; }
done

# Skill folder for Claude Code (CLI and desktop Code tab).
if [ -d "$HOME/.claude" ]; then
  mkdir -p "$HOME/.claude/skills"
  link="$HOME/.claude/skills/local-offload"
  if [ -e "$link" ] && [ ! -L "$link" ]; then echo "  skip skill: $link exists and is not a link"
  else ln -sfn "$REPO/skills/local-offload" "$link"; echo "  skill link: $link"; fi
fi

for f in $(targets); do add_block "$f"; done
found=$(targets | wc -l | tr -d ' ')
echo "Done. Agents configured: $found. Not found: $( [ -d "$HOME/.codex" ] || printf 'codex ' )$( [ -d "$HOME/.gemini" ] || printf 'gemini ' )"
echo "Undo: $REPO/scripts/install.sh --uninstall"
