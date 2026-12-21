"""Procfs snapshots reconciled with optional process connector notifications."""
import os
import socket
import struct
import time
from itertools import islice

from .common import TEMP, PKG, Cache

HZ = os.sysconf("SC_CLK_TCK")
PAGE = os.sysconf("SC_PAGE_SIZE")


def read(path, size=8192):
    with open(path, "rb", buffering=0) as f:
        return f.read(size)


def parse_stat(buf):
    # comm can itself contain ')' or a newline.
    end = buf.rindex(b")")
    comm = os.fsdecode(buf[buf.index(b"(") + 1:end])
    cols = buf[end+2:].split()
    return comm, int(cols[1]), int(cols[19]), int(cols[11])+int(cols[12]), int(cols[21])*PAGE


def fields(buf):
    return dict(v.split(b":", 1) for v in buf.splitlines() if b":" in v)


def connector():
    s = socket.socket(socket.AF_NETLINK, socket.SOCK_DGRAM, 11)
    try:
        s.bind((0, 1))
        s.setblocking(False)
        # nlmsghdr has four 32-bit words, cn_msg four plus two u16.
        msg = struct.pack("=IHHIII", 40, 3, 0, 1, s.getsockname()[0], 1)
        s.sendto(msg + struct.pack("=IIIHHI", 1, 1, 0, 4, 0, 1), (0, 0))
        return s
    except BaseException:
        s.close()
        raise


def decode_cn(buf):
    if len(buf) < 56:
        raise ValueError("short connector message")
    length, typ = struct.unpack_from("=IH", buf)
    idx, val, seq, _, size = struct.unpack_from("=IIIIH", buf, 16)
    if typ != 3 or length > len(buf) or (idx, val) != (1, 1) or size+36 > length or size < 20:
        raise ValueError("unexpected connector message")
    what, cpu, ns = struct.unpack_from("=IIQ", buf, 36)
    if not what:
        return what, cpu, seq, ns, struct.unpack_from("=I", buf, 52)[0], 0
    pid, group = struct.unpack_from("=II", buf, 52)
    other = 0
    if what == 1:
        other = group
        pid, group = struct.unpack_from("=II", buf, 60)
    elif what in (4, 64, 256):
        other = struct.unpack_from("=I", buf, 64)[0]
    return what, cpu, seq, ns, group if pid == group else 0, other


class Processes:
    def __init__(self, cfg, emit, issue):
        self.c, self.emit, self.issue = cfg, emit, issue
        self.table, self.metrics, self.pending, self.seq = {}, {}, Cache(4096), {}
        self.passno = self.cursor = 0
        self.packaging = False
        try:
            self.boot = read("/proc/sys/kernel/random/boot_id").decode().strip()
        except OSError:
            self.boot = os.urandom(16).hex()
            issue("boot_id_unavailable")

    def alive(self, pid):
        p = self.table.get(pid)
        if not p:
            return None
        try:
            if parse_stat(read("/proc/%d/stat" % pid))[2] == p["start"]:
                return p
        except (OSError, ValueError, IndexError):
            pass

    def context(self, p):
        if not p:
            return {}
        chain = []
        q = p
        for _ in range(5):
            parent = self.table.get(q["ppid"])
            if (not parent or q["start"] < parent["start"] or
                    q.get("parent_id", parent["proc"]) != parent["proc"]):
                break
            chain.append([parent["proc"], parent["exe"][:256]])
            q = parent
        return dict(p, ancestors=chain)

    def one(self, pid, now, initial=False, force=False):
        root = "/proc/%d/" % pid
        prev = self.table.get(pid)
        try:
            comm, ppid, start, ticks, rss = parse_stat(read(root+"stat"))
            same = prev and prev["start"] == start
            if prev and not same:
                self.exit(pid)
            if not same and len(self.table) >= self.c["max_pids"]:
                self.issue("pid_limit")
                return
            path, inode, changed = "", "", False
            try:
                path = os.readlink(root+"exe")
                st = os.stat(root+"exe")
                inode = "%x:%x" % (st.st_dev, st.st_ino)
                if path.startswith("/") and not path.endswith(" (deleted)"):
                    # Only compare a host path in the same mount namespace.
                    if path.startswith(("/usr/bin/", "/usr/sbin/", "/usr/local/bin/")) and path.count("/") <= 4:
                        try:
                            host = os.stat(path, follow_symlinks=False)
                            if (host.st_dev, host.st_ino) != (st.st_dev, st.st_ino):
                                changed = os.readlink(root+"ns/mnt") == os.readlink("/proc/self/ns/mnt")
                        except OSError:
                            pass
            except PermissionError:
                self.issue("proc_exe_denied")
            except OSError:
                pass
            if not path and not rss and not same:
                return
            info = fields(read(root+"status"))
            uid, euid = map(int, info[b"Uid"].split()[:2])
            gid, egid = map(int, info[b"Gid"].split()[:2])
            cap = int(info[b"CapEff"].strip(), 16)
            tracer = int(info[b"TracerPid"])
            ident = "%s:%d:%d" % (self.boot, pid, start)
            p = dict(pid=pid, ppid=ppid, proc=ident, start=start, comm=comm[:64],
                     uid=uid, euid=euid, gid=gid, egid=egid, caps=cap, tracer=tracer,
                     exe=path[:768], inode=inode, replaced=changed)
            parent = self.table.get(ppid)
            if same and prev["ppid"] == ppid and prev.get("parent_id"):
                p["parent_id"] = prev["parent_id"]
            elif parent and parent["start"] <= start:
                p["parent_id"] = parent["proc"]
            new = not same or prev["inode"] != inode or prev["exe"] != p["exe"] or force
            keys = ("euid", "uid", "egid", "gid", "tracer", "caps", "replaced", "comm")
            delta = {k: prev[k] for k in keys if same and prev[k] != p[k]}
            if new or delta:
                if parse_stat(read(root+"stat"))[2] != start:
                    self.issue("proc_race")
                    return
            self.table[pid] = p
            if new or delta:
                self.emit("exec" if new else "identity", **self.context(p),
                          previous=delta, initial=initial)
            self.measure(root, p, ticks, rss, now)
            if path and (new and path.startswith(TEMP) or (pid+self.passno) % 15 == 0):
                self.inspect(root, p)
            return p
        except PermissionError:
            self.issue("proc_denied")
        except (FileNotFoundError, ProcessLookupError):
            pass
        except (OSError, ValueError, IndexError, KeyError):
            self.issue("proc_partial")

    def inspect(self, root, p):
        try:
            for line in read(root+"maps", 131072).splitlines():
                col = line.split(None, 5)
                if len(col) >= 5 and col[1].startswith(b"rwx") and (
                        len(col) == 5 or b"memfd:" in col[5]):
                    self.emit("mapping", **self.context(p))
                    break
            with os.scandir(root+"fd") as it:
                for entry in islice(it, 96):
                    try:
                        dest = os.readlink(entry.path)
                    except OSError:
                        continue
                    if dest.startswith("/proc/") and dest.endswith("/mem"):
                        target = dest[6:-4]
                        if target.isdigit() and int(target) != p["pid"] and self.alive(p["pid"]):
                            self.emit("access", **self.context(p), op="open_mem", success=True,
                                      target_pid=int(target))
                            break
        except PermissionError:
            self.issue("maps_denied")
        except OSError:
            pass

    def measure(self, root, p, ticks, rss, now):
        pid = p["pid"]
        old = self.metrics.get(pid)
        if old and now-old[0] < 0.15:
            return
        io = None
        try:
            data = fields(read(root+"io", 1024))
            io = int(data[b"read_bytes"])+int(data[b"write_bytes"])
        except PermissionError:
            self.issue("proc_io_denied")
        except (OSError, KeyError):
            pass
        streak = 0
        if old:
            dt = now-old[0]
            cpu = round((ticks-old[1])*100/HZ/dt, 1)
            rate = int(max(0, io-old[2])/dt) if io is not None and old[2] is not None else 0
            if cpu >= 85 or rss > 1536*1024**2 or rate > 64*1024**2:
                streak = old[3]+1
                if streak in (3, 8) or streak % 30 == 0:
                    self.emit("load", **self.context(p), cpu=cpu, rss=rss, io_bps=rate, samples=streak)
        self.metrics[pid] = now, ticks, io, streak

    def exit(self, pid):
        p = self.table.pop(pid, None)
        self.metrics.pop(pid, None)
        if p:
            self.emit("exit", pid=pid, proc=p["proc"], exe=p["exe"], uid=p["uid"],
                      age_ms=max(0, int((time.clock_gettime(time.CLOCK_BOOTTIME)-p["start"]/HZ)*1000)))

    def scan(self):
        with os.scandir("/proc") as it:
            ids = list(islice((int(f.name) for f in it if f.name.isdigit()), self.c["max_pids"]+1))
        complete = len(ids) <= self.c["max_pids"]
        if not complete:
            self.issue("pid_limit")
        for pid in self.table.keys()-set(ids):
            if complete or not self.alive(pid):
                self.exit(pid)
        now = time.monotonic()
        for pid in sorted(ids):
            self.one(pid, now, not self.passno)
        self.passno += 1
        self.packaging = any(p["exe"] in PKG and not p["euid"] and not p["replaced"]
                             for p in self.table.values())

    def owners(self, wanted):
        result = {}
        ids = list(self.table)
        left = self.c["max_fds"]
        for idx, pid in enumerate(ids[self.cursor:]+ids[:self.cursor]):
            root = "/proc/%d/fd" % pid
            try:
                with os.scandir(root) as it:
                    for f in it:
                        if left <= 0:
                            self.cursor = (self.cursor+idx+1) % len(ids)
                            self.issue("fd_limit")
                            return result
                        left -= 1
                        try:
                            link = os.readlink(f.path)
                        except OSError:
                            continue
                        if link.startswith("socket:["):
                            ino = int(link[8:-1])
                            if ino in wanted and self.alive(pid):
                                result.setdefault(ino, self.table[pid])
                                if len(result) == len(wanted):
                                    return result
            except PermissionError:
                self.issue("fd_denied")
            except (OSError, ValueError):
                pass
        return result

    def cn(self, data):
        what, cpu, seq, ns, pid, value = decode_cn(data)
        if not what:
            if pid:
                raise PermissionError("proc connector rejected")
            return True
        if cpu in self.seq and (seq-self.seq[cpu]) % 2**32 != 1:
            self.issue("connector_sequence_gap")
        self.seq[cpu] = seq
        if not pid:
            return
        if what == 1:
            if len(self.pending) >= self.pending.capacity:
                self.issue("fork_cache_full")
            self.pending.put(pid, (value, ns))
        elif what == 0x80000000:
            item = self.pending.pop(pid, None)
            if pid in self.table and not self.alive(pid):
                self.exit(pid)
            elif item and ns >= item[1]:
                self.emit("short", pid=pid, ppid=item[0], age_ms=(ns-item[1])//1000000,
                          proc="%s:%d:fork%d" % (self.boot, pid, item[1]))
        elif what in (2, 4, 64, 256, 512):
            p = self.one(pid, time.monotonic(), force=what == 2)
            if what == 256 and value:
                self.emit("trace", **(self.context(p) if p else {"pid": pid}), actor_pid=value)
            elif what == 2 and not p:
                self.issue("exec_gone")
