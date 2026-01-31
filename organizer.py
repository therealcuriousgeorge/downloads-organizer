#!/usr/bin/env python3
"""Downloads Organizer

- Recursively scans the Downloads folder (configurable).
- Summarizes file contents to generate user-friendly filenames.
- Trashes `.dmg` files older than a configurable threshold using `send2trash`.
- Renames files to a sanitized name prefixed with creation date (YYYY-MM-DD_) when missing.
- Moves files into subfolders by type (images, documents, archives, installers, others).
- Safe by default: run with `--dry-run` to preview actions. Use `--confirm-trash` to enable actual trashing.
"""

from __future__ import annotations

import argparse
import logging
import mimetypes
import os
import re
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional

from send2trash import send2trash

try:
    from PIL import Image
except Exception:
    Image = None  # type: ignore

try:
    import PyPDF2
except Exception:
    PyPDF2 = None  # type: ignore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger("downloads_organizer")

EXT_MAP: Dict[str, str] = {
    # images
    "jpg": "Images",
    "jpeg": "Images",
    "png": "Images",
    "gif": "Images",
    "heic": "Images",
    "webp": "Images",
    # documents
    "pdf": "Documents",
    "doc": "Documents",
    "docx": "Documents",
    "xls": "Documents",
    "xlsx": "Documents",
    "ppt": "Documents",
    "pptx": "Documents",
    "txt": "Documents",
    "md": "Documents",
    # archives
    "zip": "Archives",
    "tar": "Archives",
    "gz": "Archives",
    "tgz": "Archives",
    "rar": "Archives",
    # installers
    "dmg": "Installers",
    "pkg": "Installers",
    "exe": "Installers",
    "msi": "Installers",
    # media
    "mp4": "Video",
    "mov": "Video",
    "mp3": "Audio",
}

DATE_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_")
SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._()-]")


def sanitize_name(name: str) -> str:
    name = name.strip()
    name = name.replace(" ", "_")
    name = SAFE_NAME_RE.sub("", name)
    name = re.sub(r"_+", "_", name)
    return name or "untitled"


def date_prefix_for_path(p: Path) -> str:
    try:
        stat = p.stat()
        ctime = getattr(stat, "st_birthtime", None) or stat.st_mtime
    except Exception:
        ctime = p.stat().st_mtime
    return datetime.fromtimestamp(ctime).strftime("%Y-%m-%d")


def unique_destination(dest: Path) -> Path:
    if not dest.exists():
        return dest
    stem = dest.stem
    suffix = dest.suffix
    i = 1
    while True:
        candidate = dest.with_name(f"{stem} ({i}){suffix}")
        if not candidate.exists():
            return candidate
        i += 1


def is_older_than(p: Path, days: int) -> bool:
    try:
        stat = p.stat()
        mtime = stat.st_mtime
    except Exception:
        mtime = p.stat().st_mtime
    return (datetime.now() - datetime.fromtimestamp(mtime)) > timedelta(days=days)


def summarize_text_file(p: Path, max_chars: int = 60) -> Optional[str]:
    try:
        with p.open("r", errors="ignore") as f:
            for _ in range(20):
                line = f.readline()
                if not line:
                    break
                line = line.strip()
                if line:
                    s = line.replace("\n", " ")
                    return s[:max_chars]
    except Exception:
        return None
    return None


def summarize_pdf(p: Path, max_chars: int = 60) -> Optional[str]:
    if PyPDF2 is None:
        return None
    try:
        with p.open("rb") as f:
            reader = PyPDF2.PdfReader(f)
            if reader.pages:
                text = reader.pages[0].extract_text() or ""
                for line in text.splitlines():
                    line = line.strip()
                    if line:
                        return line[:max_chars]
    except Exception:
        return None
    return None


def summarize_image(p: Path) -> Optional[str]:
    if Image is None:
        return None
    try:
        with Image.open(p) as img:
            info = img._getexif() or {}
            # try common EXIF fields
            for key in (270, 305, 306):  # ImageDescription, Software, DateTime
                val = info.get(key)
                if val:
                    return str(val)[:60]
            # fallback to size
            w, h = img.size
            return f"Image_{w}x{h}"
    except Exception:
        return None


def generate_summary(p: Path) -> str:
    # Prefer content-based summaries for common types
    mime, _ = mimetypes.guess_type(p.name)
    base: Optional[str] = None
    if mime and mime.startswith("text"):
        base = summarize_text_file(p)
    elif p.suffix.lower() == ".pdf":
        base = summarize_pdf(p)
    elif mime and mime.startswith("image"):
        base = summarize_image(p)
    # fallback: use original name (without date prefix)
    if not base:
        name_no_prefix = DATE_PREFIX_RE.sub("", p.stem)
        base = name_no_prefix
    base = sanitize_name(base)
    return base or "untitled"


def organize(
    downloads_dir: Path,
    dry_run: bool = True,
    trash_dmgs: bool = True,
    recursive: bool = True,
    dmg_age_days: int = 7,
    confirm_trash: bool = False,
    content_summary: bool = True,
) -> None:
    if not downloads_dir.exists():
        logger.error("Downloads directory %s does not exist", downloads_dir)
        return

    target_folder_names = set(EXT_MAP.values()) | {"Others"}

    files = [p for p in (downloads_dir.rglob("*") if recursive else downloads_dir.iterdir()) if p.is_file()]

    for p in sorted(files):
        # skip files already inside target folders
        if any(parent.name in target_folder_names for parent in p.parents if parent != downloads_dir):
            continue

        ext = p.suffix.lower().lstrip(".")

        # DMG handling with age check
        if ext == "dmg" and trash_dmgs:
            if is_older_than(p, dmg_age_days):
                logger.info("DMG older than %sd: %s", dmg_age_days, p)
                if dry_run:
                    logger.info("(dry-run) Would send to Trash: %s", p)
                else:
                    if confirm_trash:
                        try:
                            send2trash(str(p))
                            logger.info("Trashed: %s", p)
                        except Exception as e:
                            logger.error("Failed to trash %s: %s", p, e)
                    else:
                        logger.warning("Not trashed because --confirm-trash not set: %s", p)
            else:
                logger.info("DMG not old enough to trash: %s", p)
            continue

        # Determine new filename
        ext_with_dot = p.suffix
        if content_summary:
            summary = generate_summary(p)
            new_stem = summary
        else:
            new_stem = DATE_PREFIX_RE.sub("", p.stem)
        date_prefix = date_prefix_for_path(p)
        candidate_name = f"{date_prefix}_{new_stem}{ext_with_dot}"
        candidate_name = sanitize_name(candidate_name)

        target_folder_name = EXT_MAP.get(ext, "Others")
        target_folder = downloads_dir / target_folder_name
        target_folder.mkdir(exist_ok=True)
        dest = unique_destination(target_folder / candidate_name)

        logger.info("Moving: %s -> %s/%s", p, target_folder_name, dest.name)
        if not dry_run:
            try:
                shutil.move(str(p), str(dest))
            except Exception as e:
                logger.error("Failed to move %s: %s", p, e)

    # Remove empty directories that are not target folders
    for d in sorted((d for d in downloads_dir.rglob("*") if d.is_dir()), reverse=True):
        if d == downloads_dir:
            continue
        if d.name in target_folder_names:
            continue
        try:
            if not any(d.iterdir()):
                logger.info("Removing empty directory: %s", d)
                if not dry_run:
                    d.rmdir()
        except Exception:
            pass


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Organize Downloads folder weekly.")
    p.add_argument("--downloads-dir", default=str(Path.home() / "Downloads"))
    p.add_argument("--no-dry-run", dest="dry_run", action="store_false", help="Actually perform file moves and trashes")
    p.add_argument("--no-trash-dmgs", dest="trash_dmgs", action="store_false", help="Do not trash .dmg files")
    p.add_argument("--no-recursive", dest="recursive", action="store_false", help="Do not scan subfolders")
    p.add_argument("--age-days", dest="dmg_age_days", type=int, default=7, help="Age in days before .dmg files are eligible for trashing")
    p.add_argument("--confirm-trash", dest="confirm_trash", action="store_true", help="Actually send eligible .dmg files to Trash (requires not --dry-run)")
    p.add_argument("--no-content-summary", dest="content_summary", action="store_false", help="Do not generate filenames from file contents")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    downloads_dir = Path(args.downloads_dir).expanduser().resolve()
    logger.info("Scanning: %s (dry_run=%s, trash_dmgs=%s, recursive=%s, age_days=%s, content_summary=%s)", downloads_dir, args.dry_run, args.trash_dmgs, args.recursive, args.dmg_age_days, args.content_summary)
    organize(
        downloads_dir,
        dry_run=args.dry_run,
        trash_dmgs=args.trash_dmgs,
        recursive=args.recursive,
        dmg_age_days=args.dmg_age_days,
        confirm_trash=args.confirm_trash,
        content_summary=args.content_summary,
    )


if __name__ == "__main__":
    main()
