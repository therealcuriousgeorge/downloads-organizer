#!/usr/bin/env bash
# @raycast.schemaVersion 1
# @raycast.title Download optimizer — Run & Trash
# @raycast.mode compact
# @raycast.icon 📁
# @raycast.packageName Downloads Organizer
# @raycast.description Runs the organizer and trashes eligible .dmg installers when confirmed
# @raycast.author GitHub Copilot

set -euo pipefail

# Configuration — edit only if necessary
PROJECT_ROOT="/Users/realvenkat/Documents/Code/VSCode/downloads-organizer"
DOWNLOADS_DIR="$HOME/Downloads"
VENV_PYTHON="$PROJECT_ROOT/.venv/bin/python"

# Determine python interpreter
if [ -x "$VENV_PYTHON" ]; then
  PY="$VENV_PYTHON"
else
  PY="$(command -v python3 || command -v python || true)"
fi

if [ -z "$PY" ]; then
  echo "No Python interpreter found. Create a venv with --install-venv or install Python 3." >&2
  exit 1
fi

# Safety: default is dry-run. To perform destructive run, re-run with --force
FORCE=false
if [ "${1:-}" = "--force" ]; then
  FORCE=true
fi

# Run and capture output to parse counts
TMP_LOG="$(mktemp -t download-optimizer-log.XXXXXX)"
trap 'rm -f "$TMP_LOG"' EXIT

if [ "$FORCE" = false ]; then
  echo "Dry-run: showing planned actions. To actually move files and trash DMGs re-run with --force"
  "$PY" "$PROJECT_ROOT/organizer.py" --downloads-dir "$DOWNLOADS_DIR" 2>&1 | tee "$TMP_LOG"
  EXIT=${PIPESTATUS[0]:-0}
else
  echo "Running organizer (this will move files and trash eligible DMGs)..."
  "$PY" "$PROJECT_ROOT/organizer.py" --downloads-dir "$DOWNLOADS_DIR" --no-dry-run --confirm-trash 2>&1 | tee "$TMP_LOG"
  EXIT=${PIPESTATUS[0]:-0}
fi

if [ $EXIT -ne 0 ]; then
  echo "Organizer exited with code $EXIT" >&2
  exit $EXIT
fi

# Summarize impact by counting organizer log lines
MOVED_COUNT=$(grep -c "Moving:" "$TMP_LOG" || true)
TRASHED_COUNT=$(grep -c "Trashed:" "$TMP_LOG" || true)
DRY_TAG=""
if [ "$FORCE" = false ]; then
  DRY_TAG=" (dry-run - no changes made)"
fi

echo
echo "Summary: ${MOVED_COUNT} file(s) would be moved, ${TRASHED_COUNT} .dmg file(s) would be trashed.${DRY_TAG}"

if [ "$FORCE" = true ]; then
  echo "Note: files moved and trashed are in your Downloads and Trash respectively."
fi

exit 0

