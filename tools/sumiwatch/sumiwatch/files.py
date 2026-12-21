"""Parent-directory inotify plus incremental reconciliation, no symlink descent."""
import ctypes
import hashlib
import os
import stat
import struct
import time
from collections import deque

from .common import TEMP, token, directory, pinned
from .process import read

FIXED = """
/etc/passwd /etc/group /etc/shadow /etc/gshadow /etc/sudoers /etc/ld.so.preload
/etc/ld.so.conf /etc/hosts /etc/resolv.conf /etc/nsswitch.conf /etc/crontab
/etc/anacrontab /etc/profile /etc/bash.bashrc /etc/environment /etc/rc.local
/etc/modules /etc/pam.conf /etc/sysctl.conf /etc/nftables.conf /etc/apt/sources.list
/etc/apt/trusted.gpg /var/lib/dpkg/status /usr/sbin/sumiwatch
/usr/lib/systemd/system/sumiwatch.service /etc/systemd/system/sumiwatch.service
/run/systemd/resolve/resolv.conf /run/systemd/resolve/stub-resolv.conf
/run/NetworkManager/resolv.conf /etc/network/interfaces /etc/ssh/sshd_config
""".split()
TREES = """
/etc/sudoers.d /etc/ssh /etc/systemd/system /usr/lib/systemd/system
/run/systemd/system /etc/systemd/user /usr/lib/systemd/user
/etc/cron.d /etc/cron.hourly /etc/cron.daily /etc/cron.weekly /etc/cron.monthly
/var/spool/cron /etc/profile.d /etc/xdg/autostart /etc/ld.so.conf.d /etc/pam.d
/etc/security /etc/modules-load.d /etc/modprobe.d /etc/sysctl.d /etc/iptables
/etc/nftables.d /etc/ufw /etc/firewalld /etc/network/interfaces.d
/etc/apt/sources.list.d /etc/apt/apt.conf.d /etc/apt/keyrings /etc/apt/trusted.gpg.d
/etc/dpkg/dpkg.cfg.d /etc/sumiwatch /usr/lib/sumiwatch /usr/local/bin
/usr/local/sbin /usr/bin /usr/sbin
""".split()
SHELLS = ".profile .bash_profile .bashrc .zshrc .zprofile .xprofile .xsession .ssh/authorized_keys .ssh/authorized_keys2 .ssh/config .ssh/rc .config/fish/config.fish".split()
IN_ATTRIB, CLOSE_WRITE, MOVED_FROM, MOVED_TO = 4, 8, 64, 128
CREATE, DELETE, GONE, OVERFLOW, IGNORED, ISDIR = 256, 512, 3072, 16384, 32768, 0x40000000
MASK = IN_ATTRIB | CLOSE_WRITE | MOVED_FROM | MOVED_TO | CREATE | DELETE | GONE
LIBC = ctypes.CDLL(None, use_errno=True)


def targets(c):
    leaves, trees = set(), set(c["watch_extra"])
    if c["watch_defaults"]:
        leaves.update(FIXED)
        trees.update(TREES)
        homes = {"/root"}
        for line in read("/etc/passwd", 262144).splitlines():
            cols = line.split(b":")
            if len(cols) >= 7 and cols[5].startswith(b"/home/") and b".." not in cols[5]:
                homes.add(os.fsdecode(cols[5]))
            if len(homes) >= 128:
                break
        for home in homes:
            leaves.update(home+"/"+s for s in SHELLS)
            trees.update(home+s for s in ("/.config/autostart", "/.config/systemd/user"))
    return leaves, trees


def signature(parent, name, limit, old=None):
    fd = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=parent)
    try:
        st = os.fstat(fd)
        sig = [st.st_mode, st.st_uid, st.st_gid, st.st_dev, st.st_ino,
               st.st_size, st.st_mtime_ns, st.st_ctime_ns]
        if old and sig == old[:8]:
            return old
        if stat.S_ISDIR(st.st_mode):
            return sig[:5]+[0, 0, 0, "", ""]
        if stat.S_ISLNK(st.st_mode):
            return sig+[token(os.readlink("", dir_fd=fd)), ""]
        digest = attr = ""
        if stat.S_ISREG(st.st_mode):
            with open("/proc/self/fd/%d" % fd, "rb", buffering=0) as f:
                try:
                    attr = os.getxattr(f.fileno(), "security.capability").hex()[:96]
                except OSError:
                    pass
                if 0 < st.st_size <= limit:
                    buf = f.read(st.st_size)
                    if len(buf) != st.st_size or os.fstat(f.fileno()).st_ctime_ns != st.st_ctime_ns:
                        raise OSError("file changed during read")
                    digest = hashlib.sha256(buf).hexdigest()
        return sig+[digest, attr]
    finally:
        os.close(fd)


def unpack_inotify(buf):
    i = 0
    while i+16 <= len(buf):
        wd, mask, cookie, length = struct.unpack_from("=iIII", buf, i)
        i += 16
        if length > len(buf)-i:
            raise ValueError("truncated inotify")
        name = os.fsdecode(buf[i:i+length].split(b"\0", 1)[0])
        i += length
        if "/" in name or name in (".", ".."):
            raise ValueError("inotify component")
        yield wd, mask, name
    if i != len(buf):
        raise ValueError("trailing data")


class Files:
    def __init__(self, c, emit, issue):
        self.c, self.emit, self.issue = c, emit, issue
        self.fixed, self.trees = targets(c)
        self.temp = {d[:-1] for d in TEMP[:3]} if c["watch_defaults"] else set()
        self.saved, self.watches, self.dirs = {}, {}, set()
        self.fd = LIBC.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
        if self.fd < 0:
            issue("inotify_unavailable")
        self.work, self.initial, self.again, self.next = None, True, False, 0
        self.dirty = set()
        self.partial = False
        self.packaging = False
        self.batch = {}

    def close(self):
        if self.work:
            self.work.close()
        if self.fd >= 0:
            os.close(self.fd)
            self.fd = -1

    def watch(self, d, path):
        if self.fd < 0:
            return
        if len(self.watches) >= 4096 and path not in self.dirs:
            self.issue("watch_limit")
            return
        wd = LIBC.inotify_add_watch(self.fd, os.fsencode("/proc/self/fd/%d" % d), MASK)
        if wd == -1:
            self.issue("watch_failed")
        else:
            self.watches[wd] = path
            self.dirs.add(path)

    def match(self, path):
        return path in self.fixed or any(path == t or path.startswith(t+"/") for t in self.trees)

    def update(self, parent, path, live=False, removed=False):
        old = self.saved.get(path)
        if not old and len(self.saved) >= self.c["max_files"]:
            self.partial = True
            self.issue("file_limit")
            return
        try:
            sig = None if removed else signature(parent, os.path.basename(path),
                                                  self.c["hash_kib"]*1024, old)
        except FileNotFoundError:
            sig = None
        except OSError:
            self.partial = True
            self.issue("file_unreadable")
            return
        if sig:
            self.saved[path] = sig
        else:
            self.saved.pop(path, None)
        if old != sig:
            if live or not self.initial:
                self.emit("file", path=path, before=old, after=sig, package=self.packaging,
                          action=("delete" if not sig else "modify" if old else "create"),
                          source="inotify" if live else "rescan")
            elif sig:
                self.batch[path] = token(str(sig))
                if len(self.batch) >= 18:
                    self.flush()
        elif live and not sig and removed:
            self.emit("transient", path=path, action="removed")

    def flush(self):
        if self.batch:
            self.emit("inventory", files=self.batch)
            self.batch = {}

    def walk(self):
        self.partial = False
        seen, visited, todo = set(), set(), deque(sorted(self.trees))
        for path in sorted(self.fixed | self.trees | self.temp):
            base = path if path in self.temp else os.path.dirname(path)
            while base != "/":
                try:
                    with pinned(base) as d:
                        self.watch(d, base)
                        if path in self.fixed and base == os.path.dirname(path):
                            self.update(d, path)
                            seen.add(path)
                    break
                except (FileNotFoundError, NotADirectoryError):
                    base = os.path.dirname(base)
                except OSError:
                    self.partial = True
                    self.issue("directory_denied")
                    break
            yield
        while todo:
            base = todo.popleft()
            if base in visited:
                continue
            visited.add(base)
            try:
                with pinned(base) as d:
                    self.watch(d, base)
                    with os.scandir("/proc/self/fd/%d" % d) as stream:
                        for f in stream:
                            path = base+"/"+f.name
                            if len(seen) >= self.c["max_files"] or len(path) > 768:
                                self.partial = True
                                self.issue("file_limit")
                                break
                            if f.is_dir(follow_symlinks=False) and path.count("/") <= 16:
                                todo.append(path)
                            self.update(d, path)
                            seen.add(path)
                            yield
            except (FileNotFoundError, NotADirectoryError):
                pass
            except OSError:
                self.issue("directory_denied")
                self.partial = True
            yield
        if self.partial:
            self.issue("inventory_partial")
        if not self.partial:
            for path in self.saved.keys()-seen:
                if path not in self.dirty:
                    self.update(None, path, removed=True)
                yield
        if self.initial:
            self.flush()
            self.emit("inventory_end", partial=self.partial)
        self.initial = False
        self.dirty.clear()

    def step(self, now):
        if not self.work and now >= self.next:
            self.work = self.walk()
        if self.work:
            stop = time.monotonic()+0.012
            for _ in range(128):
                if next(self.work, False) is False:
                    self.work = None
                    self.next = now+(2 if self.again else self.c["rescan_seconds"])
                    self.again = False
                    break
                if time.monotonic() >= stop:
                    break

    def rescan(self):
        if self.work:
            self.again = True
        else:
            self.next = min(self.next, time.monotonic()+1)

    def drain(self):
        for wd, mask, name in unpack_inotify(os.read(self.fd, 32768)):
            if mask & OVERFLOW:
                self.issue("inotify_queue_overflow")
                self.rescan()
                continue
            base = self.watches.get(wd)
            if not base:
                continue
            if mask & (IGNORED | GONE):
                self.watches.pop(wd, None)
                self.dirs.discard(base)
                self.rescan()
                continue
            if not name:
                continue
            path = base+"/"+name
            if base in self.temp and not self.match(path):
                if mask & (MOVED_TO | CLOSE_WRITE | IN_ATTRIB) and not mask & ISDIR:
                    try:
                        with pinned(base) as d:
                            st = os.stat(name, dir_fd=d, follow_symlinks=False)
                        if stat.S_ISREG(st.st_mode) and st.st_mode & 0o111:
                            self.emit("stage", path_id=token(path), uid=st.st_uid,
                                      inode="%x:%x" % (st.st_dev, st.st_ino))
                    except OSError:
                        pass
                continue
            if mask & ISDIR and (self.match(path) or any(
                    entry.startswith(path+"/") for entry in self.fixed | self.trees)):
                self.rescan()
            if not self.match(path):
                continue
            if len(self.dirty) < self.c["max_files"] and self.work:
                self.dirty.add(path)
            try:
                with pinned(base) as d:
                    self.update(d, path, True, mask & (DELETE | MOVED_FROM))
            except OSError:
                self.issue("file_race")
                self.rescan()
