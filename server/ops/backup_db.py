#!/usr/bin/env python3
"""Daily backup of AnotherEidos ae.db (sqlite online backup API), keep last 14."""
import sqlite3, os, glob, time, sys

SRC = "/opt/anothereidos-server/data/ae.db"
DST_DIR = "/opt/anothereidos-server/ops/backups"
os.makedirs(DST_DIR, exist_ok=True)
stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
dst = os.path.join(DST_DIR, "ae-%s.db" % stamp)

src = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True)
out = sqlite3.connect(dst)
with out:
    src.backup(out)
out.close()
src.close()

chk = sqlite3.connect("file:%s?mode=ro" % dst, uri=True)
ok = chk.execute("PRAGMA integrity_check").fetchone()[0]
tables = [r[0] for r in chk.execute(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
counts = {t: chk.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
          for t in tables}
chk.close()
for suffix in ("-shm", "-wal"):
    if os.path.exists(dst + suffix):
        os.remove(dst + suffix)
print("backup %s integrity=%s tables=%s" % (dst, ok, counts))
if ok != "ok":
    sys.exit(1)

files = sorted(glob.glob(os.path.join(DST_DIR, "ae-*.db")))
for old in files[:-14]:
    os.remove(old)
    print("pruned", old)

# App self-rotates access.log at 10MB keeping .1-.3; prune rotated logs >30d.
for f in glob.glob("/opt/anothereidos-server/data/access.log.*"):
    if time.time() - os.path.getmtime(f) > 30 * 86400:
        os.remove(f)
        print("pruned old log", f)
