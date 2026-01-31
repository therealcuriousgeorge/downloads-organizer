#!/bin/bash
set -euo pipefail

PLIST_SRC="$(pwd)/com.realvenkat.downloads-organizer.plist"
PLIST_DEST="$HOME/Library/LaunchAgents/com.realvenkat.downloads-organizer.plist"

if [ ! -f "$PLIST_SRC" ]; then
  echo "Plist not found at $PLIST_SRC"
  exit 1
fi

cp "$PLIST_SRC" "$PLIST_DEST"
launchctl unload "$PLIST_DEST" 2>/dev/null || true
launchctl load "$PLIST_DEST"

echo "Installed and loaded LaunchAgent: $PLIST_DEST"

echo "Edit the plist ($PLIST_DEST) if you want a different weekday/hour/minute or command arguments."
