#!/usr/bin/env python3
import re
import shutil
from pathlib import Path

DATE_RE = re.compile(r'^(?P<date>\d{4}-\d{2}-\d{2})_(?P<rest>.+)$')
folders = ['Documents','Images','Others']
base = Path.home() / 'Downloads'
renamed = []
errors = []

for f in folders:
    d = base / f
    if not d.exists():
        continue
    for p in sorted(d.iterdir()):
        if p.is_file():
            m = DATE_RE.match(p.name)
            if m:
                date = m.group('date')
                rest = m.group('rest')
                stem = Path(rest).stem
                ext = Path(rest).suffix
                newname = f"{stem}_{date}{ext}"
                dest = d / newname
                # make unique if collision
                if dest.exists():
                    i = 1
                    while True:
                        candidate = dest.with_name(f"{Path(newname).stem} ({i}){Path(newname).suffix}")
                        if not candidate.exists():
                            dest = candidate
                            break
                        i += 1
                try:
                    shutil.move(str(p), str(dest))
                    renamed.append((str(p.relative_to(base)), str(dest.relative_to(base))))
                except Exception as e:
                    errors.append((str(p), str(e)))

print('Renamed files:')
for old, new in renamed:
    print(f"{old} -> {new}")
print('\nTotal renamed:', len(renamed))
if errors:
    print('\nErrors:')
    for p, e in errors:
        print(p, e)
