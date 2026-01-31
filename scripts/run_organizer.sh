#!/usr/bin/env bash
set -euo pipefail

# Run the Downloads Organizer from the project. Intended for use from Raycast or cron.
# Usage examples:
#   ./scripts/run_organizer.sh               # dry-run
#   ./scripts/run_organizer.sh --no-dry-run --confirm-trash
#   ./scripts/run_organizer.sh --install-venv  # create .venv and install deps

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="$PROJECT_ROOT/.venv"
PYTHON=""

show_help() {
  cat <<EOF
Usage: $(basename "$0") [options]

Options:
  --downloads-dir DIR     Path to Downloads folder (default: ~/Downloads)
  --no-dry-run            Actually move files and optionally trash DMGs (default: dry-run)
  --confirm-trash         Trash eligible .dmg files (must be used with --no-dry-run)
  --age-days N            Age in days to consider .dmg files for trashing (default: 7)
  --no-recursive          Do not scan subfolders
  --no-content-summary    Do not summarize file contents for filenames
  --install-venv          Create a Python venv at .venv and install required packages
  --install-launchagent   Install the provided LaunchAgent (runs the organizer weekly)
  -h, --help              Show this help

Examples:
  $(basename "$0") --no-dry-run --confirm-trash --age-days 14
  $(basename "$0") --install-venv
EOF
}

# Default values
DOWNLOADS_DIR="$HOME/Downloads"
DRY_RUN=true
CONFIRM_TRASH=false
AGE_DAYS=7
RECURSIVE=true
CONTENT_SUMMARY=true
INSTALL_VENV=false
INSTALL_LAUNCHAGENT=false

# Parse args
while [[ $# -gt 0 ]]; do
  case "$1" in
    --downloads-dir) DOWNLOADS_DIR="$2"; shift 2;;
    --no-dry-run) DRY_RUN=false; shift;;
    --confirm-trash) CONFIRM_TRASH=true; shift;;
    --age-days) AGE_DAYS="$2"; shift 2;;
    --no-recursive) RECURSIVE=false; shift;;
    --no-content-summary) CONTENT_SUMMARY=false; shift;;
    --install-venv) INSTALL_VENV=true; shift;;
    --install-launchagent) INSTALL_LAUNCHAGENT=true; shift;;
    -h|--help) show_help; exit 0;;
    *) echo "Unknown arg: $1"; show_help; exit 2;;
  esac
done

# Optional: install venv and deps
if [ "$INSTALL_VENV" = true ]; then
  if [ -d "$VENV_DIR" ]; then
    echo "Virtualenv already exists at $VENV_DIR"
  else
    echo "Creating virtualenv at $VENV_DIR..."
    python3 -m venv "$VENV_DIR"
    "$VENV_DIR/bin/python" -m pip install --upgrade pip
    # install minimal, Pillow optional (may require system libs)
    "$VENV_DIR/bin/python" -m pip install send2trash PyPDF2 || true
    echo "Virtualenv ready. To enable image EXIF support, install Pillow:"
    echo "  brew install libjpeg libpng zlib && $VENV_DIR/bin/python -m pip install Pillow"
  fi
fi

# Determine python to use
if [ -x "$VENV_DIR/bin/python" ]; then
  PYTHON="$VENV_DIR/bin/python"
else
  PYTHON="$(command -v python3 || command -v python)"
fi

if [ -z "$PYTHON" ]; then
  echo "No Python interpreter found. Install Python 3 or run with --install-venv." >&2
  exit 1
fi

# Optionally install LaunchAgent
if [ "$INSTALL_LAUNCHAGENT" = true ]; then
  if [ -x "$PROJECT_ROOT/install_launchagent.sh" ]; then
    echo "Installing LaunchAgent..."
    "$PROJECT_ROOT/install_launchagent.sh"
  else
    echo "install_launchagent.sh not found or not executable." >&2
  fi
fi

# Build command
CMD=("$PYTHON" "$PROJECT_ROOT/organizer.py" "--downloads-dir" "$DOWNLOADS_DIR")
if [ "$DRY_RUN" = false ]; then
  CMD+=("--no-dry-run")
fi
if [ "$CONFIRM_TRASH" = true ]; then
  CMD+=("--confirm-trash")
fi
if [ "$RECURSIVE" = false ]; then
  CMD+=("--no-recursive")
fi
if [ "$CONTENT_SUMMARY" = false ]; then
  CMD+=("--no-content-summary")
fi
if [ "$AGE_DAYS" != "7" ]; then
  CMD+=("--age-days" "$AGE_DAYS")
fi

# Run
echo "Running: ${CMD[*]}"
"${CMD[@]}"
EXIT_CODE=$?

if [ $EXIT_CODE -ne 0 ]; then
  echo "Organizer failed with exit code $EXIT_CODE" >&2
else
  echo "Organizer completed (exit $EXIT_CODE)."
fi

exit $EXIT_CODE
