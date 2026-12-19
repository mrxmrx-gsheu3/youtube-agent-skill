#!/usr/bin/env bash
set -euo pipefail

SKILL_NAME="youtube-agent-skill"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${1:---all}"

install_into() {
  local dest="$1"
  local label="$2"
  mkdir -p "$dest"
  cp -f "$SRC_DIR/SKILL.md" "$dest/SKILL.md"
  cp -f "$SRC_DIR/AGENTS.md" "$dest/AGENTS.md"
  rm -rf "$dest/scripts"
  cp -r "$SRC_DIR/scripts" "$dest/scripts"
  echo "[+] Installed for $label -> $dest"
}

case "$TARGET" in
  --claude)   install_into "$HOME/.claude/skills/$SKILL_NAME" "Claude Code" ;;
  --gemini)   install_into "$HOME/.gemini/skills/$SKILL_NAME" "Gemini CLI" ;;
  --codex)    install_into "$HOME/.codex/skills/$SKILL_NAME" "OpenAI Codex CLI" ;;
  --opencode) install_into "$HOME/.config/opencode/skills/$SKILL_NAME" "OpenCode" ;;
  --cursor)
    install_into "$PWD/.cursor/skills/$SKILL_NAME" "Cursor"
    mkdir -p "$PWD/.cursor/rules"
    cp -f "$SRC_DIR/.cursor/rules/youtube-agent-skill.mdc" "$PWD/.cursor/rules/"
    ;;
  --windsurf)
    install_into "$PWD/.windsurf/skills/$SKILL_NAME" "Windsurf"
    mkdir -p "$PWD/.windsurf/rules"
    cp -f "$SRC_DIR/.windsurf/rules/youtube-agent-skill.md" "$PWD/.windsurf/rules/"
    ;;
  --copilot)
    mkdir -p "$PWD/.github"
    cp -f "$SRC_DIR/.github/copilot-instructions.md" "$PWD/.github/copilot-instructions.md"
    install_into "$PWD/.github/skills/$SKILL_NAME" "GitHub Copilot"
    ;;
  --all|*)
    install_into "$HOME/.claude/skills/$SKILL_NAME" "Claude Code"
    install_into "$HOME/.gemini/skills/$SKILL_NAME" "Gemini CLI"
    install_into "$HOME/.codex/skills/$SKILL_NAME" "OpenAI Codex CLI"
    install_into "$HOME/.config/opencode/skills/$SKILL_NAME" "OpenCode"
    install_into "$PWD/.cursor/skills/$SKILL_NAME" "Cursor (current project)"
    mkdir -p "$PWD/.cursor/rules"
    cp -f "$SRC_DIR/.cursor/rules/youtube-agent-skill.mdc" "$PWD/.cursor/rules/"
    install_into "$PWD/.windsurf/skills/$SKILL_NAME" "Windsurf (current project)"
    mkdir -p "$PWD/.windsurf/rules"
    cp -f "$SRC_DIR/.windsurf/rules/youtube-agent-skill.md" "$PWD/.windsurf/rules/"
    ;;
esac

if command -v python3 >/dev/null 2>&1; then
  python3 -m pip install --quiet -r "$SRC_DIR/requirements.txt" || true
fi
echo "[✓] Done! Optional: install ffmpeg (for keyframes) and faster-whisper (if a video has no captions)."
