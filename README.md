# Downloads Organizer ✅

Small macOS utility to run weekly and tidy your `Downloads` folder:

Features
- Moves files into folders by type (`Images/`, `Documents/`, `Archives/`, `Installers/`, `Others/`).
- Sanitizes filenames and prefixes them with the creation date if missing (e.g. `2026-01-31_my_file.pdf`).
- Trashes `.dmg` files (uses `send2trash`) to avoid accidental app installer drags.
- Safe by default: use `--dry-run` to preview actions.

Quick start
1. Create a virtualenv and install requirements:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Test a dry-run against your Downloads:

```bash
python organizer.py --downloads-dir ~/Downloads
```

3. To actually perform actions:

```bash
python organizer.py --no-dry-run
```

4. To run weekly, install the provided `launchd` plist with the `install_launchagent.sh` script (edit the plist if you want a different schedule).

Notes & customization
- The script is intentionally conservative. Unrecognized extensions go into `Others/`.
- Adjust `EXT_MAP` in `organizer.py` to change folder mapping.
- The script now scans subfolders by default and will generate user-friendly filenames by summarizing file contents when possible (text first line, PDF first-page text, or image EXIF/size).
- `.dmg` files are only sent to Trash when older than a configurable threshold (`--age-days`, default 7) and only if `--confirm-trash` is passed (and not running `--dry-run`). This avoids accidental removal by a background service.
- Use `--no-content-summary` to keep original filenames (still sanitized and date-prefixed).
- The launchd plist uses `StartCalendarInterval` for weekly scheduling — edit the `Weekday`, `Hour`, and `Minute` keys to change when it runs.

Run from Raycast (or any script runner) 🚀
You can call a lightweight Bash wrapper `scripts/run_organizer.sh` which activates the project virtualenv (if present), installs minimal dependencies optionally, and runs the organizer with the usual flags.

Example Raycast setup:
1. Add a new "Script Command" in Raycast and point it at `~/path/to/downloads-organizer/scripts/run_organizer.sh`.
2. Set the script type to "Bash", and (optionally) add arguments like `--no-dry-run --confirm-trash` to perform actions rather than preview.
3. Optionally check "Keep open" if you want to see the script output in Raycast.

Quick examples:
- Dry-run from Raycast: `scripts/run_organizer.sh`
- Move files and trash eligible DMGs: `scripts/run_organizer.sh --no-dry-run --confirm-trash`

Import to Raycast (one-click) 📥
A pre-made import file for Raycast is included in `raycast/download-optimizer.ray` so you can add the command in one click:

1. Open Raycast → Extensions → Import Command
2. Choose `raycast/download-optimizer.ray` from this repository
3. The command will import as "Download optimizer" and run the project script automatically when executed

Tip: If Raycast runs the script outside the repo, set `DOWNLOADS_ORGANIZER_ROOT` in the command's environment variables or use `--project-root /path/to/downloads-organizer`.

Security & Safety
- Always try `--dry-run` first. Use `--confirm-trash` to enable actual trashing of eligible `.dmg` files.

License: MIT
