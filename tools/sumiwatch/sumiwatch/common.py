"""Limits, trusted paths and configuration. No NSS or network name lookups."""
import hashlib
import json
import os
import re
import stat
import time
from collections import OrderedDict
from contextlib import contextmanager

CONFIG = "/etc/sumiwatch/config.json"
STATE = "/var/lib/sumiwatch"
LEVELS = ("INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL")
RULES = {
    "exec": "Temporary, anonymous, hidden or deceptive executable",
    "lineage": "Unusual ancestry or shell",
    "privilege": "Credentials or capability gain",
    "access": "Trace, cross-process access or executable mapping",
    "resource": "Sustained process load",
    "integrity": "Protected files, privileges or persistence changed",
    "network": "Unusual process/peer or exported listener",
    "volume": "Unusual transfer or connection rate",
    "scan": "Many ports on a single host",
    "periodic": "Regular or long-lived suspicious connection",
    "dns": "Repeated long, diverse query labels",
    "route": "Route or interface changed",
    "vpn": "Unexpected interface for a public destination",
    "chain": "Correlated activity including execution and egress",
}
LIMITS = {
    "proc_seconds": (4, 0.2, 300), "net_seconds": (4, 0.2, 300),
    "rescan_seconds": (900, 5, 86400), "checkpoint_seconds": (300, 5, 3600),
    "learn_hours": (48, 0, 720), "dedup_seconds": (600, 1, 86400),
    "retention_days": (14, 1, 365), "segment_kib": (2048, 16, 65536),
    "segments": (8, 2, 64), "events_per_second": (40, 1, 10000),
    "max_pids": (4096, 32, 16384), "max_sockets": (8192, 32, 32768),
    "max_files": (16384, 64, 65536), "max_fds": (32768, 512, 262144),
    "hash_kib": (2048, 0, 32768), "tx_mib": (128, 1, 65536),
    "rx_mib": (512, 1, 65536), "min_score": (40, 20, 100),
}
DEFAULT = {k: v[0] for k, v in LIMITS.items()}
DEFAULT.update(version=1, watch_defaults=True, watch_extra=[], proc_connector=True,
               sock_diag=True, dnsmasq_log="", audit_log="", vpn_interfaces=[],
               vpn_exempt=[], allow=[], disabled=[])
TEMP = ("/tmp/", "/var/tmp/", "/dev/shm/", "/run/user/")
BROWSER = {"chromium", "chrome", "firefox", "firefox-esr", "brave", "opera", "vivaldi"}
SHELL = {"sh", "dash", "bash", "zsh", "ksh", "fish", "perl", "ruby", "php", "node"}
PKG = {"/usr/bin/dpkg", "/usr/bin/apt", "/usr/bin/apt-get", "/usr/bin/unattended-upgrade"}


class Cache(OrderedDict):
    def __init__(self, capacity):
        super().__init__()
        self.capacity = capacity

    def put(self, key, value):
        self[key] = value
        self.move_to_end(key)
        if len(self) > self.capacity:
            self.popitem(last=False)
        return value


def token(value):
    return hashlib.sha256(value.encode("utf8", "surrogatepass")).hexdigest()[:32]


def valid_path(p):
    return (type(p) is str and p.startswith("/") and 1 < len(p) <= 512
            and all(v not in ("", ".", "..") for v in p.split("/")[1:])
            and p.isprintable() and len(p.split("/")) <= 40)


def validate(raw):
    if type(raw) is not dict or raw.keys() - DEFAULT.keys():
        raise ValueError("invalid or unknown config fields")
    cfg = DEFAULT | raw
    for k, value in cfg.items():
        sample = DEFAULT[k]
        if k in LIMITS:
            _, low, high = LIMITS[k]
            types = (int, float) if low == 0.2 else (int,)
            if type(value) not in types or not low <= value <= high:
                raise ValueError(k)
        elif type(sample) is not type(value):
            raise ValueError(k)
        elif isinstance(value, list):
            if len(value) > 256 or any(type(s) is not str for s in value):
                raise ValueError(k)
            if k == "disabled":
                if not set(value) <= RULES.keys():
                    raise ValueError(k)
            elif k == "vpn_interfaces":
                if any(not re.fullmatch(r"[a-zA-Z0-9_.-]{1,15}", s) for s in value):
                    raise ValueError(k)
            elif k == "vpn_exempt":
                import ipaddress
                for s in value:
                    ipaddress.ip_network(s)
            elif not all(map(valid_path, value)):
                raise ValueError(k)
        elif isinstance(value, str) and value and not valid_path(value):
            raise ValueError(k)
    if cfg["version"] != 1:
        raise ValueError("unsupported config version")
    if len(json.dumps(cfg)) > 60000:
        raise ValueError("config size")
    return cfg


def directory(path, trusted=False):
    """Pin every component. Never follow a symlink even in a home directory."""
    fd = os.open("/", os.O_PATH | os.O_DIRECTORY)
    try:
        for part in os.path.abspath(path).split("/"):
            if not part:
                continue
            new = os.open(part, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = new
            if trusted:
                s = os.fstat(fd)
                if s.st_uid != 0 or s.st_mode & 0o022:
                    raise PermissionError("unsafe directory")
        return fd
    except BaseException:
        os.close(fd)
        raise


@contextmanager
def pinned(path):
    fd = directory(path)
    try:
        yield fd
    finally:
        os.close(fd)


def regular(parent, name, owner=None):
    fd = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=parent)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or (owner is not None and (
                st.st_uid != owner or st.st_mode & 0o022 or st.st_nlink != 1)):
            raise PermissionError("unsafe regular file")
        return open("/proc/self/fd/%d" % fd, "rb", buffering=0)
    finally:
        os.close(fd)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def load_config(path):
    fd = directory(os.path.dirname(os.path.abspath(path)), os.geteuid() == 0)
    try:
        with regular(fd, os.path.basename(path), os.geteuid()) as f:
            data = f.read(65537)
        if len(data) > 65536:
            raise ValueError("config too large")
        return validate(json.loads(data, object_pairs_hook=unique))
    finally:
        os.close(fd)


def atomic(folder, name, data):
    """Write only in an already validated private directory."""
    fd = directory(folder)
    tmp = ".new-" + name
    try:
        try:
            os.unlink(tmp, dir_fd=fd)
        except FileNotFoundError:
            pass
        out = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                      0o600, dir_fd=fd)
        with os.fdopen(out, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, name, src_dir_fd=fd, dst_dir_fd=fd)
        sync = os.open(".", os.O_DIRECTORY, dir_fd=fd)
        try:
            os.fsync(sync)
        finally:
            os.close(sync)
    finally:
        os.close(fd)


def encoded(obj):
    return json.dumps(obj, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode()


def local_account():
    with open("/etc/passwd", "rb") as f:
        for line in f:
            if line.startswith(b"sumiwatch:"):
                uid, gid = map(int, line.split(b":")[2:4])
                if min(uid, gid) > 0:
                    return uid, gid
    raise ValueError("install the dedicated local account first")


def timestamp(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + "Z"
