"""Bounded JSONL journals. Human output is rendered from the same records."""
import datetime
import json
import io
import os
import stat
import sys
import time
from collections import Counter

from .common import LEVELS, encoded, pinned, regular, timestamp

MAX_LINE = 24576
STREAMS = ("events", "alerts", "health")


def name(stream, index=0):
    return stream+".jsonl"+("."+str(index) if index else "")


class Journal:
    def __init__(self, folder, c):
        self.folder, self.cfg = folder, c
        self.files, self.errors = {}, Counter()
        self.days = {}
        self.limits = dict(events=c["events_per_second"], alerts=24, health=12)
        self.credit = {k: 4*v for k, v in self.limits.items()}
        self.last = {k: time.monotonic() for k in self.limits}
        self.last_error = -1e10
        self.expire()

    def fail(self, key):
        self.errors[key] += 1
        if time.monotonic()-self.last_error >= 30:
            print("sumiwatch: "+key, file=sys.stderr, flush=True)
            self.last_error = time.monotonic()

    def expire(self):
        cutoff = time.time()-self.cfg["retention_days"]*86400
        with pinned(self.folder) as folder:
            for stream in STREAMS:
                for i in range(64):
                    fname = name(stream, i)
                    try:
                        st = os.stat(fname, dir_fd=folder, follow_symlinks=False)
                        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != os.geteuid():
                            self.fail("unsafe_journal")
                            continue
                        if (i >= self.cfg["segments"] or st.st_mtime < cutoff
                                or st.st_size > self.cfg["segment_kib"]*1024):
                            if not i and stream in self.files:
                                self.files.pop(stream).close()
                            os.unlink(fname, dir_fd=folder)
                        elif not i and stream in self.files and not os.path.samestat(
                                st, os.fstat(self.files[stream].fileno())):
                            self.files.pop(stream).close()
                            self.fail("journal_replaced")
                    except FileNotFoundError:
                        if not i and stream in self.files:
                            self.files.pop(stream).close()
                            self.fail("journal_deleted")
                    except OSError:
                        self.fail("journal_expiry")

    def rotate(self, stream):
        if stream in self.files:
            self.files.pop(stream).close()
        with pinned(self.folder) as folder:
            for i in range(self.cfg["segments"]-1, 0, -1):
                try:
                    os.replace(name(stream, i-1), name(stream, i),
                               src_dir_fd=folder, dst_dir_fd=folder)
                except FileNotFoundError:
                    pass

    def open(self, stream):
        with pinned(self.folder) as d:
            fd = os.open(name(stream), os.O_RDWR | os.O_APPEND | os.O_CREAT |
                         os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=d)
        f = os.fdopen(fd, "a+b", buffering=0)
        try:
            st = os.fstat(fd)
            if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1
                    or st.st_uid != os.geteuid() or st.st_mode & 0o077):
                raise PermissionError
            if st.st_size and os.pread(fd, 1, st.st_size-1) != b"\n":
                f.write(b"\n")
                self.errors["incomplete_tail"] += 1
            self.days[stream] = int(st.st_mtime//86400)
            self.files[stream] = f
            return f
        except BaseException:
            f.close()
            raise

    def write(self, stream, obj):
        now = time.monotonic()
        rate = self.limits[stream]
        self.credit[stream] = min(4*rate, self.credit[stream]+rate*(now-self.last[stream]))
        self.last[stream] = now
        if self.credit[stream] < 1:
            self.errors[stream+"_rate_limited"] += 1
            return
        self.credit[stream] -= 1
        try:
            obj = dict(obj, utc=timestamp(obj.get("t", time.time())), written=time.time())
            buf = encoded(obj)+b"\n"
            if len(buf) > min(MAX_LINE, self.cfg["segment_kib"]*1024):
                obj = {k: v for k, v in obj.items() if k not in ("ancestors", "related", "before", "after")}
                obj["truncated"] = True
                buf = encoded(obj)+b"\n"
                self.errors["record_truncated"] += 1
                if len(buf) > min(MAX_LINE, self.cfg["segment_kib"]*1024):
                    self.fail("oversize_record")
                    return
            f = self.files.get(stream) or self.open(stream)
            if (f.tell()+len(buf) > self.cfg["segment_kib"]*1024 or
                    self.days[stream] != int(time.time()//86400)):
                self.rotate(stream)
                f = self.open(stream)
            if f.write(buf) != len(buf):
                raise OSError("short write")
        except (ValueError, TypeError, OSError, OverflowError, RecursionError):
            if stream in self.files:
                self.files.pop(stream).close()
            self.fail(stream+"_write_failure")

    def close(self):
        for f in self.files.values():
            f.close()
        self.files.clear()


def human(obj):
    def safe(val):
        return str(val).encode("unicode_escape", "backslashreplace").decode("ascii")
    fields = ("utc", "severity", "score", "rule", "kind", "pid", "exe", "path", "ip",
              "dport", "reasons", "check", "counts", "status", "incident", "link")
    return " ".join(k+"="+safe(obj[k])[:1536] for k in fields if k in obj)


def records(folder, stream, owner, follow=False):
    idx = 63
    offset, identity = 0, None
    while True:
        try:
            with pinned(folder) as d, io.BufferedReader(regular(d, name(stream, idx), owner)) as f:
                st = os.fstat(f.fileno())
                if identity == st.st_ino and st.st_size >= offset:
                    f.seek(offset)
                identity = st.st_ino
                while True:
                    start = f.tell()
                    raw = f.readline(MAX_LINE+1)
                    if not raw:
                        break
                    if not raw.endswith(b"\n"):
                        if len(raw) <= MAX_LINE:
                            f.seek(start)
                            break
                        while raw and not raw.endswith(b"\n"):
                            raw = f.readline(MAX_LINE)
                        continue
                    try:
                        obj = json.loads(raw)
                        if (type(obj) is dict and type(obj.get("t")) in (float, int)
                                and 0 < obj["t"] < 1e11 and obj.get("severity", "INFO") in LEVELS):
                            encoded(obj)
                            yield obj
                    except (ValueError, RecursionError, OverflowError):
                        continue
                offset = f.tell()
        except FileNotFoundError:
            pass
        if idx:
            idx -= 1
        elif follow:
            time.sleep(.35)
        else:
            return


def parse_date(v):
    return datetime.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
