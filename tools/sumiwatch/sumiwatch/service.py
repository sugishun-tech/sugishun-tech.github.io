"""Least-privilege two-process supervision with bounded one-way IPC."""
import ctypes
import fcntl
import json
import os
import select
import signal
import socket
import stat
import sys
import time
from collections import Counter

from .common import STATE, encoded, local_account, pinned
from .engine import Engine
from .feeds import Feed
from .files import Files
from .journal import Journal
from .network import Network
from .process import Processes, connector

LIBC = ctypes.CDLL(None, use_errno=True)
MAX_PACKET = 65536


def restrict():
    if LIBC.prctl(38, 1, 0, 0, 0) != 0:
        raise OSError("cannot set no_new_privs")


def trim_caps():
    if os.geteuid():
        return
    # Permanently remove SETUID, SETGID and optional NET_ADMIN from effective/permitted.
    header = (ctypes.c_uint32*2)(0x20080522, 0)
    data = (ctypes.c_uint32*6)()
    if LIBC.capget(header, data) != 0:
        raise OSError("capget")
    keep = (1 << 2) | (1 << 19)
    data[0] &= keep
    data[1] &= keep
    for i in range(2, 6):
        data[i] = 0
    if LIBC.capset(header, data) != 0:
        raise OSError("capset")


def check_folder(folder, uid):
    with pinned(folder) as fd:
        st = os.fstat(fd)
        if st.st_uid != uid or st.st_mode & 0o077:
            raise PermissionError("expected private state directory (0700)")


def lock(folder):
    with pinned(folder) as fd:
        out = os.open("run.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK,
                      0o600, dir_fd=fd)
    try:
        st = os.fstat(out)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != os.geteuid():
            raise PermissionError("unsafe lock")
        fcntl.flock(out, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return out
    except BaseException:
        os.close(out)
        raise


class Receiver:
    def __init__(self, cfg, folder):
        self.c, self.folder = cfg, folder
        self.j = Journal(folder, cfg)
        self.errors = Counter()
        self.engine = Engine(cfg, folder, self.j.write, self.issue)
        self.commit_at = self.prune_at = self.save_at = self.report_at = time.monotonic()
        self.count = 0

    def issue(self, key):
        self.errors[key] += 1

    def report(self):
        for kind, c in (("loss_or_degradation", self.errors), ("journal", self.j.errors),
                        ("suppressed", self.engine.suppressed)):
            if c:
                counts = dict(c)
                c.clear()
                self.j.write("health", dict(t=time.time(), kind=kind, counts=counts))

    def maintenance(self, now, end=False):
        if now >= self.commit_at or end:
            self.engine.model.commit(time.time())
            self.commit_at = now+15
        if now >= self.save_at or end:
            try:
                self.engine.model.save()
            except OSError:
                self.issue("checkpoint_failure")
            self.save_at = now+self.c["checkpoint_seconds"]
        if now >= self.prune_at:
            try:
                self.j.expire()
            except OSError:
                self.issue("expiry_failure")
            self.prune_at = now+300
        if now >= self.report_at or end:
            self.report()
            self.report_at = now+30

    def run(self, s):
        s.settimeout(1)
        self.j.write("health", dict(t=time.time(), kind="analyzer_started", pid=os.getpid(), uid=os.getuid()))
        self.report()
        clean = False
        while True:
            try:
                data = s.recv(MAX_PACKET)
            except TimeoutError:
                self.maintenance(time.monotonic())
                continue
            if not data:
                break
            try:
                event = json.loads(data)
                kind = event.pop("kind")
                if kind == "shutdown":
                    clean = True
                    break
                if kind == "health":
                    if event.get("counts", {}).get("inventory_lost"):
                        self.engine.inventory_ok = False
                    self.j.write("health", dict(event, kind="sensor"))
                else:
                    self.engine.accept(kind, **event)
                if kind == "inventory_end":
                    self.save_at = 0
                self.count += 1
            except (ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError, OSError):
                self.issue("event_error")
            self.maintenance(time.monotonic())
        self.maintenance(time.monotonic(), True)
        self.j.write("health", dict(t=time.time(), kind="shutdown" if clean else "collector_disconnected",
                                    counts={"received": self.count}))
        self.j.close()


class Sensor:
    def __init__(self, cfg, chan):
        self.s, self.c = chan, cfg
        self.s.setblocking(False)
        self.errors = Counter()
        self.sent = self.missed = 0
        self.run_flag = True
        self.lost_inventory = False
        self.ps = Processes(cfg, self.emit, self.issue)
        self.net = Network(cfg, self.ps, self.emit, self.issue)
        self.files = Files(cfg, self.emit, self.issue)
        self.feeds = [Feed(cfg[k+"_log"], k, self.ps, self.emit, self.issue, self.files.match)
                      for k in ("dnsmasq", "audit") if cfg[k+"_log"]]
        self.cn, self.ack = None, False
        if cfg["proc_connector"]:
            try:
                self.cn = connector()
            except OSError:
                self.issue("connector_unavailable")
        trim_caps()
        self.next_ack = time.monotonic()+3

    def issue(self, key):
        self.errors[key] += 1

    def emit(self, kind, **event):
        if kind == "inventory_end" and self.lost_inventory:
            event["partial"] = True
        event.setdefault("t", time.time())
        data = encoded(dict(event, kind=kind))
        if len(data) <= MAX_PACKET:
            try:
                self.s.send(data)
                self.sent += 1
                return True
            except BlockingIOError:
                pass
        self.missed += 1
        self.issue("ipc_drop")
        if kind.startswith("inventory") or kind == "file":
            self.lost_inventory = True
            self.issue("inventory_lost")
        return False

    def report(self):
        status = dict(collector=os.getpid(), processes=len(self.ps.table), sockets=len(self.net.previous),
                      files=len(self.files.saved), watches=len(self.files.watches), sent=self.sent,
                      dropped=self.missed, connector=self.ack, sock_diag=self.net.diag,
                      inotify=self.files.fd >= 0, feeds=[f.kind for f in self.feeds if f.f])
        if self.emit("health", counts=dict(self.errors), status=status):
            self.errors.clear()

    def stop(self, *_):
        self.run_flag = False

    def drain_cn(self):
        for _ in range(128):
            try:
                data, sender = self.cn.recvfrom(4096)
                if sender[0] == 0 and self.ps.cn(data):
                    self.ack = True
            except BlockingIOError:
                break
            except PermissionError:
                self.issue("connector_denied")
                self.cn.close()
                self.cn = None
                return
            except (ValueError, IndexError, OSError):
                self.issue("connector_loss")
                break

    def loop(self, duration=0):
        signal.signal(signal.SIGTERM, self.stop)
        signal.signal(signal.SIGINT, self.stop)
        start = time.monotonic()
        next_proc = next_net = next_report = next_health = start
        try:
            while self.run_flag:
                now = time.monotonic()
                if duration and now-start >= duration:
                    break
                if self.cn and not self.ack and now > self.next_ack:
                    self.issue("connector_ack_timeout")
                    self.cn.close()
                    self.cn = None
                for sensor in ("proc", "net", "files", "feeds"):
                    try:
                        if sensor == "proc" and now >= next_proc:
                            next_proc = now+self.c["proc_seconds"]
                            self.ps.scan()
                            self.files.packaging = self.ps.packaging
                            next_proc = max(next_proc, time.monotonic()+.05)
                        elif sensor == "net" and now >= next_net:
                            next_net = now+self.c["net_seconds"]
                            self.net.scan(now)
                            next_net = max(next_net, time.monotonic()+.05)
                        elif sensor == "files":
                            self.files.step(now)
                        elif sensor == "feeds":
                            for feed in self.feeds:
                                feed.poll(now)
                    except (BrokenPipeError, ConnectionResetError):
                        raise
                    except (OSError, ValueError, OverflowError, IndexError, KeyError):
                        self.issue(sensor+"_failure")
                        if sensor == "files":
                            self.files.work = None
                            self.files.next = now+5
                if now >= next_report or (self.errors and now >= next_health):
                    self.report()
                    next_report = now+60
                    next_health = now+15
                readers = [self.s]
                if self.cn:
                    readers.append(self.cn)
                if self.files.fd >= 0:
                    readers.append(self.files.fd)
                delay = .01 if self.files.work else .5 if self.feeds else 1
                ready = select.select(readers, [], [], max(0, min(delay, next_proc-now, next_net-now)))[0]
                if self.s in ready:
                    raise BrokenPipeError("analyzer exited")
                if self.cn in ready:
                    self.drain_cn()
                if self.files.fd in ready:
                    try:
                        self.files.drain()
                    except (ValueError, OSError):
                        self.issue("inotify_failure")
                        self.files.rescan()
            self.s.settimeout(2)
            self.report()
            self.emit("shutdown")
        finally:
            for feed in self.feeds:
                feed.close()
            self.files.close()
            if self.cn:
                self.cn.close()


def serve(cfg, folder, duration=0):
    os.umask(0o077)
    if os.geteuid() == 0:
        if folder != STATE:
            raise PermissionError("root requires installed paths")
        uid, gid = local_account()
    else:
        uid, gid = os.getuid(), os.getgid()
        os.makedirs(folder, mode=0o700, exist_ok=True)
    check_folder(folder, uid)
    restrict()
    tx, rx = socket.socketpair(type=socket.SOCK_SEQPACKET)
    tx.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 1048576)
    child = os.fork()
    if not child:
        tx.close()
        try:
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            if os.geteuid() == 0:
                os.setgroups([])
                os.setgid(gid)
                os.setuid(uid)
            if os.geteuid() != uid or uid == 0:
                raise PermissionError
            check_folder(folder, uid)
            guard = lock(folder)
            interrupted = os.fstat(guard).st_size != 0
            os.ftruncate(guard, 0)
            os.write(guard, b"active")
            receiver = Receiver(cfg, folder)
            if interrupted:
                receiver.issue("previous_analyzer_unclean")
            receiver.run(rx)
            os.ftruncate(guard, 0)
            os.close(guard)
            os._exit(0)
        except BaseException as err:
            print("analyzer: "+type(err).__name__, file=sys.stderr, flush=True)
            os._exit(1)
    rx.close()
    try:
        Sensor(cfg, tx).loop(duration)
    finally:
        tx.close()
        _, status = os.waitpid(child, 0)
    return os.waitstatus_to_exitcode(status)
