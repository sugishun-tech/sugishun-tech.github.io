"""No traffic generation. Socket tables, TCP_INFO and interface counters."""
import hashlib
import ipaddress
import os
import socket
import struct
import sys
import time

from .process import read


def endpoint(text):
    host, port = text.split(":")
    packed = b"".join(int(host[i:i+8], 16).to_bytes(4, sys.byteorder)
                      for i in range(0, len(host), 8))
    return str(ipaddress.ip_address(packed)), int(port, 16)


def proc_rows(name, limit):
    with open("/proc/net/"+name, encoding="ascii") as f:
        next(f, None)
        for i, line in enumerate(f):
            if i >= limit:
                raise OverflowError
            cols = line.split()
            inode = int(cols[9])
            if inode:
                local, port = endpoint(cols[1])
                remote, dport = endpoint(cols[2])
                yield dict(inode_net=inode, proto=name[:3], local=local, port=port,
                           ip=remote, dport=dport, state=int(cols[3], 16),
                           socket_uid=int(cols[7]))


def diag_row(data, proto):
    if len(data) < 72 or data[0] not in (2, 10):
        raise ValueError("inet_diag")
    size = 4 if data[0] == 2 else 16
    port, dest = struct.unpack_from("!HH", data, 4)
    uid, inode = struct.unpack_from("=II", data, 64)
    row = dict(inode_net=inode, proto=proto, local=socket.inet_ntop(data[0], data[8:8+size]),
               port=port, ip=socket.inet_ntop(data[0], data[24:24+size]), dport=dest,
               state=data[1], socket_uid=uid)
    off = 72
    while off+4 <= len(data):
        length, kind = struct.unpack_from("=HH", data, off)
        if length < 4 or off+length > len(data):
            raise ValueError("diag attribute")
        if kind == 2 and length >= 140 and proto == "tcp":
            row["acked"], row["received"] = struct.unpack_from("=QQ", data, off+4+120)
        off += (length+3) & ~3
    return row


def diag_rows(name, limit):
    af, proto = (10 if name.endswith("6") else 2), name[:3]
    with socket.socket(16, socket.SOCK_RAW, 4) as s:
        s.settimeout(0.15)
        body = struct.pack("=4BI48x", af, 6 if proto == "tcp" else 17, 2, 0, 0xffffffff)
        s.sendto(struct.pack("=IHHII", 72, 20, 0x301, 1, 0)+body, (0, 0))
        end = time.monotonic()+0.4
        while time.monotonic() < end:
            buf, _, flags, src = s.recvmsg(65536)
            if src[0] or flags & socket.MSG_TRUNC:
                raise ValueError("bad netlink response")
            off = 0
            while off+16 <= len(buf):
                n, typ, fl, seq, _ = struct.unpack_from("=IHHII", buf, off)
                if n < 16 or n+off > len(buf) or seq != 1 or fl & 16:
                    raise ValueError("interrupted dump")
                if typ == 3:
                    return
                if typ != 20:
                    raise OSError("diag unavailable")
                row = diag_row(buf[off+16:off+n], proto)
                if row["inode_net"]:
                    if limit <= 0:
                        raise OverflowError
                    limit -= 1
                    yield row
                off += (n+3) & ~3
        raise TimeoutError


def ipv4_addresses():
    with socket.socket(16, socket.SOCK_RAW, 0) as s:
        s.settimeout(.2)
        s.sendto(struct.pack("=IHHII8B", 24, 22, 0x301, 1, 0, 2, 0, 0, 0, 0, 0, 0, 0), (0, 0))
        for _ in range(64):
            buf, src = s.recvfrom(65536)
            if src[0]:
                raise ValueError("route sender")
            i = 0
            while i+16 <= len(buf):
                size, kind = struct.unpack_from("=IH", buf, i)
                if kind == 3:
                    return
                if size < 24 or size+i > len(buf) or kind != 20:
                    raise ValueError("route response")
                pos = i+24
                ip = label = None
                while pos+4 <= i+size:
                    n, tag = struct.unpack_from("=HH", buf, pos)
                    if n < 4 or pos+n > i+size:
                        raise ValueError("address attribute")
                    if tag == 2 and n == 8:
                        ip = socket.inet_ntoa(buf[pos+4:pos+8])
                    if tag == 3:
                        label = os.fsdecode(buf[pos+4:pos+n].rstrip(bytes(1)))
                    pos += (n+3)&~3
                if label and ip:
                    yield ip, label
                i += (size+3)&~3
        raise OverflowError


def interfaces(issue=lambda *a: None):
    totals, addresses = {}, {"127.0.0.1": "lo"}
    for line in read("/proc/net/dev", 262144).splitlines()[2:]:
        key, fields = line.rsplit(b":", 1)
        stats = fields.split()
        totals[os.fsdecode(key.strip())] = int(stats[0]), int(stats[8])
    try:
        addresses.update(ipv4_addresses())
    except (OSError, ValueError, OverflowError):
        issue("ipv4_interfaces_partial")
    try:
        for line in read("/proc/net/if_inet6", 262144).splitlines():
            cols = line.split()
            addresses[str(ipaddress.IPv6Address(int(cols[0], 16)))] = os.fsdecode(cols[-1])
    except FileNotFoundError:
        pass
    return totals, addresses


def routes():
    keys = []
    for path, indices in (("route", (0, 1, 2, 3, 6, 7)), ("ipv6_route", (0, 1, 2, 3, 4, 5, 8, 9))):
        try:
            with open("/proc/net/"+path, "rb") as f:
                for i, line in enumerate(f):
                    if i >= 8192:
                        raise OverflowError
                    parts = line.split()
                    keys.append(b" ".join(parts[j] for j in indices))
        except FileNotFoundError:
            continue
    return hashlib.sha256(b"\n".join(sorted(keys))).hexdigest()[:24]


class Network:
    def __init__(self, cfg, processes, emit, issue):
        self.c, self.ps, self.emit, self.issue = cfg, processes, emit, issue
        self.diag = cfg["sock_diag"]
        self.previous = {}
        self.last_route = None
        self.totals = {}
        self.last = None
        self.last_route_scan = -100

    def scan(self, now):
        try:
            totals, addresses = interfaces(self.issue)
            if now-self.last_route_scan >= 15:
                key = routes(), sorted(totals)
                if self.last_route and key != self.last_route:
                    self.emit("route", before=self.last_route[0], after=key[0],
                              added=sorted(totals.keys()-set(self.last_route[1]))[:16],
                              removed=sorted(set(self.last_route[1])-totals.keys())[:16])
                self.last_route = key
                self.last_route_scan = now
            if self.last is not None:
                for dev in totals.keys() & self.totals.keys():
                    rx, tx = [max(0, v-w) for v, w in zip(totals[dev], self.totals[dev])]
                    if dev != "lo" and (tx or rx):
                        self.emit("traffic", interface=dev, tx=tx, rx=rx,
                                  seconds=round(max(0.01, now-self.last), 3))
            self.totals = totals
        except (OSError, ValueError, IndexError, OverflowError):
            self.issue("interfaces_partial")
            addresses = {}
        rows = []
        for name in ("tcp", "tcp6", "udp", "udp6"):
            left = self.c["max_sockets"]-len(rows)
            try:
                if self.diag:
                    try:
                        chunk = list(diag_rows(name, left))
                    except (ValueError, OSError, struct.error):
                        self.issue("sock_diag_unavailable")
                        self.diag = False
                if self.diag:
                    rows.extend(chunk)
                else:
                    rows.extend(proc_rows(name, left))
            except OverflowError:
                self.issue("socket_limit")
                break
            except (ValueError, IndexError, OSError, struct.error):
                self.issue("socket_table_"+name)
        listeners = {(r["proto"], r["port"]) for r in rows if r["state"] == 10}
        known, needed, data = {}, set(), []
        for r in rows:
            listen = r["state"] == 10 or (r["proto"] == "udp" and not r["dport"])
            if not listen and not r["dport"]:
                continue
            if not listen and r["proto"] == "tcp" and r["state"] not in (1, 2, 3, 8):
                continue
            inode = r["inode_net"]
            key = inode, r["proto"], r["local"], r["port"], r["ip"], r["dport"]
            old = self.previous.get(key)
            if old and old[1] and (p := self.ps.table.get(old[1]["pid"])) and p["proc"] == old[1]["proc"]:
                known[inode] = p
            elif not old or now-old[4] > 30:
                needed.add(inode)
            data.append((r, key, old, listen))
        if needed:
            known.update(self.ps.owners(needed))
        current = {}
        for r, key, old, listen in data:
            p = known.get(r["inode_net"])
            start = old[0] if old else now
            outgoing = not listen and (r["proto"], r["port"]) not in listeners and r["state"] != 3
            r.update(interface=addresses.get(r["local"], ""), outgoing=outgoing,
                     age=int(now-start), initial=self.last is None)
            prevtx, prevrx = (old[2], old[3]) if old else (0, 0)
            total, received = r.pop("acked", 0), r.pop("received", 0)
            if not old or (p and not old[1]):
                self.emit("listen" if listen else "connect", **r, **self.ps.context(p))
            elif outgoing and (int((now-start)/1800) > int((self.last-start)/1800)
                               or total-prevtx >= 1048576 or received-prevrx >= 1048576):
                self.emit("flow", **r, **self.ps.context(p), tx=max(0, total-prevtx),
                          rx=max(0, received-prevrx), seconds=max(.01, now-self.last))
            current[key] = (start, p, total, received, now if not old or r["inode_net"] in needed else old[4])
        self.previous, self.last = current, now
