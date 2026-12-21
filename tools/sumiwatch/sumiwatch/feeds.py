"""Read-only opt-in tails of existing local Linux audit and dnsmasq logs."""
import ipaddress
import math
import os
import re
import sys
from collections import Counter

from .common import Cache, pinned, regular, token, valid_path

QUERY = re.compile(rb"\bquery\[[A-Za-z0-9-]{1,16}\] ([A-Za-z0-9_.-]{1,254}) from ([0-9a-fA-F:.]{2,45})")
AUDIT = re.compile(rb"^type=(SYSCALL|PATH|SOCKADDR|EOE) msg=audit\(([0-9.]{1,25}:[0-9]{1,20})\)")
PAIR = re.compile(rb'(?:^| )([a-z_]+)=("[^"]{0,2048}"|[^ ]{1,2048})(?= |$)')
# Only known ABIs. Never retain arguments, proctitle, environment or raw lines.
CALLS = {
    b"c000003e": {42: "connect", 59: "exec", 322: "exec", 101: "trace", 310: "readvm", 311: "writevm"},
    b"c00000b7": {203: "connect", 221: "exec", 281: "exec", 117: "trace", 270: "readvm", 271: "writevm"},
}


def dns(line):
    m = QUERY.search(line)
    if m:
        name, client = m.groups()
        labels = name.lower().strip(b".").split(b".")
        first = max(labels, key=len)
        if not first or len(first) > 63:
            return
        entropy = sum(-n/len(first)*math.log2(n/len(first)) for n in Counter(first).values())
        return dict(client=str(ipaddress.ip_address(client.decode("ascii"))),
                    zone=token(b".".join(labels[-2:]).decode()), label=token(first.decode()),
                    length=len(first), entropy=round(entropy, 3))


def astring(value):
    if value.startswith(b'"'):
        return os.fsdecode(value[1:-1])
    return os.fsdecode(bytes.fromhex(value.decode("ascii")))


def sockaddr(raw):
    b = bytes.fromhex(raw.decode("ascii"))
    af = int.from_bytes(b[:2], sys.byteorder)
    if (af == 2 and len(b) >= 8) or (af == 10 and len(b) >= 24):
        return str(ipaddress.ip_address(b[4:8] if af == 2 else b[8:24])), int.from_bytes(b[2:4], "big")


class Feed:
    def __init__(self, path, kind, ps, emit, issue, match):
        self.path, self.kind, self.ps = path, kind, ps
        self.emit, self.issue, self.match = emit, issue, match
        self.records = Cache(512)
        self.f = None
        self.started = self.skipping = False
        self.next = 0
        self.tail = b""

    def close(self):
        if self.f:
            self.f.close()
            self.f = None

    def poll(self, now):
        if now < self.next:
            return
        self.next = now+1
        try:
            with pinned(os.path.dirname(self.path)) as d:
                f = regular(d, os.path.basename(self.path), os.geteuid())
            st = os.fstat(f.fileno())
            if self.f and os.path.samestat(st, os.fstat(self.f.fileno())) and st.st_size >= self.f.tell():
                f.close()
            else:
                self.close()
                self.f = f
                self.tail = b""
                self.skipping = False
                if not self.started:
                    f.seek(0, 2)
                else:
                    self.issue(self.kind+"_rotated_gap_possible")
                self.started = True
            if st.st_size-self.f.tell() > 2097152:
                self.f.seek(-262144, 2)
                self.skipping = True
                self.issue(self.kind+"_backlog")
            parts = (self.tail+self.f.read(131072)).split(b"\n")
            self.tail = parts.pop()
            for line in parts:
                if not self.skipping and len(line) <= 8192:
                    try:
                        self.parse(line, now)
                    except (ValueError, KeyError, OverflowError):
                        self.issue(self.kind+"_malformed")
                self.skipping = False
            if len(self.tail) > 8192:
                self.tail = b""
                self.skipping = True
                self.issue(self.kind+"_oversized")
            for key, event in list(self.records.items()):
                if now-event["when"] > 1.5:
                    self.finish(self.records.pop(key))
        except OSError:
            self.issue(self.kind+"_unavailable")
            self.close()
            self.next = now+30

    def parse(self, line, now):
        if self.kind == "dnsmasq":
            q = dns(line)
            if q:
                self.emit("dns", **q)
            return
        m = AUDIT.match(line)
        if not m:
            return
        typ, seq = m.groups()
        if seq not in self.records and len(self.records) >= self.records.capacity:
            self.issue("audit_cache_limit")
        r = self.records.setdefault(seq, dict(when=now))
        if len(self.records) > self.records.capacity:
            self.records.popitem(last=False)
        if typ == b"EOE":
            self.finish(self.records.pop(seq))
            return
        fields = dict(PAIR.findall(line))
        if typ == b"SYSCALL":
            r.update(pid=int(fields[b"pid"]), uid=int(fields[b"uid"]),
                     ppid=int(fields[b"ppid"]), exe=astring(fields[b"exe"])[:768],
                     op=CALLS.get(fields[b"arch"], {}).get(int(fields[b"syscall"]), "other"),
                     success=fields.get(b"success") == b"yes")
        elif typ == b"PATH" and fields.get(b"nametype") in (b"CREATE", b"DELETE"):
            path = astring(fields[b"name"])
            if valid_path(path):
                r["path"], r["action"] = path, fields[b"nametype"].decode().lower()
        elif typ == b"SOCKADDR":
            r["peer"] = sockaddr(fields[b"saddr"])

    def finish(self, r):
        op = r.pop("op", None)
        r.pop("when")
        if not op:
            return
        peer, path = r.pop("peer", None), r.pop("path", "")
        p = self.ps.alive(r["pid"])
        if p and p["exe"] == r["exe"] and p["uid"] == r["uid"]:
            r = self.ps.context(p) | r
        r["source"] = "audit"
        if op == "connect" and peer:
            self.emit("attempt", **r, ip=peer[0], dport=peer[1], outgoing=True, proto="unknown")
        if op in ("trace", "readvm", "writevm"):
            self.emit("access", **r, op=op)
        if op == "exec" and r["success"] and not p:
            self.emit("exec", **r)
        if path and r["success"]:
            if self.match(path):
                self.emit("audit_file", path=path, **r)
            elif path.startswith(("/tmp/", "/dev/shm/", "/var/tmp/")):
                self.emit("stage", path_id=token(path), **r)
