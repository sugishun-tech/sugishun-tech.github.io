"""Process-keyed incident trails and machine-specific behavioral rules."""
import ipaddress
import math
import os
import stat
import statistics
import time
from collections import Counter, deque

from .common import BROWSER, SHELL, TEMP, Cache, token
from .model import Model

IMPORTANT = ("/etc/shadow", "/etc/gshadow", "/etc/sudoers", "/etc/pam", "/etc/ld.so.preload",
             "/etc/sumiwatch", "/usr/lib/sumiwatch", "/usr/sbin/sumiwatch")
AUTO = ("/systemd/", "/cron", "/autostart/", "/.ssh/authorized_keys", "/.bashrc",
        "/.profile", "/.zshrc", "/etc/profile", "/etc/ld.so.preload", "/etc/rc.local")
CHECK = {
    "integrity": "Compare metadata and contents locally with a trusted revision and package logs.",
    "vpn": "Check VPN policy, local address and both IPv4/IPv6 routes.",
    "privilege": "Verify the old and new credentials and the intended privilege boundary.",
    "access": "Verify debugger permissions, target ownership and loaded mappings.",
    "chain": "Reconstruct the timeline, verify the binary and inspect persistence entries.",
    "dns": "Check the resolver client and expected naming pattern.",
    "route": "Compare routes, interface changes, DHCP and VPN state.",
    "resource": "Check the workload, duration and I/O counters.",
}


def severity(n):
    return "CRITICAL" if n >= 90 else "HIGH" if n >= 70 else "MEDIUM" if n >= 40 else "LOW" if n >= 20 else "INFO"


def basename(path):
    return os.path.basename(path.removesuffix(" (deleted)"))


def evidence(e):
    return {k: e[k] for k in ("t", "kind", "proc", "pid", "exe", "path", "ip", "dport", "source",
                              "uid", "path_id", "action", "inode", "op") if k in e}


class Engine:
    def __init__(self, c, folder, write, issue):
        self.c, self.write, self.issue = c, write, issue
        self.model = Model(folder, c, issue)
        self.incidents, self.stages = Cache(2048), Cache(2048)
        self.bursts, self.pulses, self.zones = Cache(1024), Cache(4096), Cache(1024)
        self.seen, self.suppressed = Cache(4096), Counter()
        self.new_files = {}
        self.recent = deque(maxlen=64)
        self.exempts = [ipaddress.ip_network(v) for v in c["vpn_exempt"]]
        self.inventory_ok = True
        self.serial = 0

    def alert(self, rule, score, why, e, trail=(), key=None, incident=None, **context):
        if rule in self.c["disabled"]:
            return
        score = min(score, 100)
        now = e["t"]
        if score >= 30:
            self.model.veto(e.get("proc"), now)
        if score < self.c["min_score"]:
            return
        if (score < 70 and e.get("exe") in self.c["allow"]
                and rule in ("network", "resource", "volume", "lineage", "periodic")):
            self.suppressed["allow"] += 1
            return
        group = rule, key or e.get("exe") or e.get("interface") or e.get("path") or e.get("ip"), why[0]
        old, high = self.seen.get(group, (-1e12, 0))
        if 0 <= now-old < self.c["dedup_seconds"] and score <= high:
            self.suppressed[rule] += 1
            return
        self.seen.put(group, (now, score))
        self.write("alerts", dict(e, severity=severity(score), score=score, rule=rule, reasons=why,
                                  incident=incident or token(str((now, group, self.serial))),
                                  related=list(trail)[-8:], check=CHECK.get(rule,
                                  "Verify executable origin, ancestry, owner and network activity."), **context))

    def mark(self, pid, now, score, e, reasons, prior=()):
        if not pid:
            return
        old = self.incidents.get(pid)
        if old and now-old["t"] <= 300 and e["kind"] != "exec":
            score = max(score, old["score"])
            prior = old["events"]
            reasons = list(dict.fromkeys(old["why"]+reasons))[:8]
        self.incidents.put(pid, dict(t=now, score=score, why=reasons, events=[*prior, evidence(e)][-6:],
                                    id=token(pid+str(now)) if not old else old["id"], uid=e.get("uid")))
        self.model.veto(pid, now)

    def accept(self, kind, **e):
        now = e.setdefault("t", time.time())
        self.serial += 1
        e["kind"] = kind
        proc, exe = e.get("proc", ""), e.get("exe", "")
        if kind == "inventory":
            for path, digest in e["files"].items():
                self.new_files[path] = digest
            return
        if kind == "inventory_end":
            if self.new_files is not None:
                old = self.model.files
                if e["partial"] or not self.inventory_ok:
                    self.new_files = old | self.new_files
                    if len(self.new_files) > self.c["max_files"]:
                        self.issue("partial_inventory_full")
                        self.new_files = None
                        return
                if old:
                    for path in old.keys() | self.new_files.keys():
                        if old.get(path) != self.new_files.get(path):
                            self.file(dict(t=now, kind="offline", path=path, action="changed_since_checkpoint",
                                           old_digest=old.get(path), new_digest=self.new_files.get(path)))
                if self.new_files != old:
                    self.model.files = self.new_files
                    self.model.changed = True
            self.new_files = None
            return
        if kind == "stage":
            self.stages.put(e["path_id"], evidence(e))
            return
        if kind == "exec" and exe:
            e["unfamiliar"] = not self.model.known("exe:"+exe, now)
        if kind in ("connect", "attempt") and exe and e.get("ip"):
            e["unfamiliar_peer"] = not self.model.known("peer:%s:%s:%s" % (exe, e["ip"], e["dport"]), now)
        if kind not in ("traffic", "mapping", "load") or (kind == "load" and e.get("samples") == 3):
            self.write("events", e)
        if kind in ("exec", "identity", "mapping", "trace", "load", "access"):
            self.process(e)
        elif kind in ("listen", "connect", "attempt", "flow", "traffic"):
            self.network(e)
        elif kind in ("file", "audit_file"):
            if kind == "file":
                dest = self.new_files if self.new_files is not None else self.model.files
                if e["after"]:
                    if len(dest) < self.c["max_files"] or e["path"] in dest:
                        dest[e["path"]] = token(str(e["after"]))
                else:
                    dest.pop(e["path"], None)
                self.model.changed = True
            self.file(e)
        elif kind == "route":
            self.alert("route", 25, ["route or interface changed"], e)
        elif kind == "dns":
            self.dns(e)
        elif kind == "short" and e["age_ms"] < 500:
            self.burst(e, ("short", e["ppid"]), 150, 10, "rapid short-lived children")

    def process(self, e):
        now, kind = e["t"], e["kind"]
        proc, exe = e.get("proc", ""), e.get("exe", "")
        name = basename(exe)
        anc = e.get("ancestors", [])
        before = e.get("previous", {})
        incident = self.incidents.get(proc)
        if kind == "exec":
            self.incidents.pop(proc, None)
            incident = None
        if kind == "load":
            level = 55 if incident else 25
            self.alert("resource", level, ["sustained resource demand"], e)
            return
        if kind in ("mapping", "trace", "access") or e.get("tracer"):
            score = 80 if e.get("op") == "writevm" else 60 if incident else 30
            why = ["cross-process memory or tracing"] if kind != "mapping" else ["anonymous writable executable mapping"]
            if kind == "access" and e.get("op") == "open_mem":
                score = 65
            if kind == "access" and not e.get("success"):
                score = 35
            self.alert("access", score, why, e)
            if score >= 40:
                self.mark(proc, now, score, e, why)
            if kind != "identity" and kind != "exec":
                return
        if before:
            gains = [k for k in ("uid", "gid", "euid", "egid") if before.get(k, 0) and e[k] == 0]
            caps = e.get("caps", 0) & ~before.get("caps", e.get("caps", 0))
            if gains or caps:
                expected = exe in ("/usr/bin/sudo", "/usr/bin/su", "/usr/bin/passwd", "/usr/bin/pkexec")
                score = 30 if expected and not e.get("replaced") else 80 if gains or caps & 0x280000 else 50
                why = ["credential or effective capability gain"]
                self.alert("privilege", score, why, e, fields=gains, added_caps=caps)
                if score >= 40:
                    self.mark(proc, now, score, e, why)
        if not exe:
            return
        parent = basename(anc[0][1]) if anc else ""
        browser = any(basename(a[1]) in BROWSER for a in anc[:3])
        shell = name in SHELL or name.startswith("python")
        temp = exe.startswith(TEMP)
        anonymous = exe.startswith(("/memfd:", "memfd:"))
        unknown = not self.model.known("exe:"+exe, now)
        edge = "spawn:"+parent+":"+exe
        uncommon = not self.model.known(edge, now)
        comm = e.get("comm", "")
        deceptive = bool(comm and comm != name[:15] and comm in {"systemd", "sshd", "kworker", "cron", "dbus-daemon", "sudo"})
        stage = self.stages.get(token(exe))
        if stage and (not 0 <= now-stage["t"] <= 180 or stage.get("inode", e.get("inode")) != e.get("inode")):
            stage = None
        why, score = [], 0
        if temp:
            why.append("execution from a temporary location")
            score += 32
        if anonymous:
            why.append("memory-backed executable")
            score += 70
        elif exe.endswith(" (deleted)") or e.get("replaced"):
            why.append("executable unlinked or inode differs")
            score += 25 if exe.startswith("/usr/") and not temp else 50
        if deceptive:
            why.append("system process name differs from executable")
            score += 55
        if browser and (shell or temp or (unknown and not exe.startswith(("/usr/", "/opt/", "/app/")))):
            why.append("browser ancestry and unusual child")
            score += 35 if shell or temp else 20
        if shell and parent in ("nginx", "apache2", "redis-server", "postgres", "mysqld"):
            why.append("server spawned an interpreter")
            score += 55
        if stage:
            why.append("recent file creation candidate")
            score += 5
        if temp and e.get("euid") == 0:
            why.append("privileged temporary executable")
            score += 28
        if score and unknown:
            why.append("unfamiliar executable")
            score += 5
        if score and uncommon and now-self.model.created >= self.c["learn_hours"]*3600:
            why.append("unfamiliar parent edge")
            score += 4
        if temp and not browser and score < 50:
            score = min(score, 35)
        if score >= 20:
            prior = [stage] if stage else []
            for ident, _ in anc[:2]:
                a = self.incidents.get(ident)
                if a and 0 <= now-a["t"] < 180:
                    prior = a["events"]+prior
                    break
            self.mark(proc, now, score, e, why, prior)
            self.alert("exec" if temp or anonymous or deceptive or not browser else "lineage",
                       score, why, e, prior, incident=self.incidents.get(proc, {}).get("id"))
        elif not before and not e.get("tracer"):
            self.model.observe(proc, "exe:"+exe, now)
            self.model.observe(proc, edge, now)

    def file(self, e):
        path, now = e["path"], e["t"]
        persist = any(x in path for x in AUTO)
        core = path.startswith(IMPORTANT)
        sig, old = e.get("after"), e.get("before")
        gain = bool(sig and stat.S_ISREG(sig[0]) and
                    ((sig[0] & 0o6000 & ~(old[0] if old else 0)) or
                     (sig[9] and (not old or sig[9] != old[9]))))
        writable = bool(sig and not stat.S_ISLNK(sig[0]) and sig[0] & 2)
        score = 85 if gain or writable or path == "/etc/ld.so.preload" else 70 if core else 50 if persist else 40
        reason = ["protected path changed"]
        if gain or writable:
            reason.append("set-ID/capability gain or world-writable")
        if e.get("package") and not core and not gain and not writable:
            score = 22
            reason.append("concurrent package activity, writer not verified")
        if persist:
            for t, proc in reversed(self.recent):
                a = self.incidents.get(proc)
                if not a or not 0 <= now-t <= 180 or a["t"] != t:
                    continue
                if e.get("proc") and e["proc"] != proc:
                    continue
                if sig and a["uid"] not in (None, 0, sig[1]) and sig[1] != 0:
                    continue
                exact = e.get("proc") == proc
                self.alert("chain", 98 if exact else 90,
                           ["execution, egress and persistence candidate", *a["why"]], e,
                           a["events"], key=proc, incident=a["id"],
                           link="audit PID candidate" if exact else "time proximity only, writer unknown")
                return
        group = os.path.dirname(path) if not core and not gain and not writable else path
        self.alert("integrity", score, reason, e, key=group)

    def burst(self, e, key, threshold, seconds, why, distinct=None):
        q = self.bursts.get(key)
        if q is None:
            q = self.bursts.put(key, deque(maxlen=256))
        now = e["t"]
        q.append((now, distinct))
        while q and now-q[0][0] > seconds:
            q.popleft()
        if len(q) >= threshold:
            n = len({v for _, v in q}) if distinct is not None else len(q)
            if n >= threshold:
                self.alert("scan" if distinct is not None else "volume",
                           65 if distinct is not None else 42, [why], e, count=n, seconds=seconds)
                q.clear()

    def network(self, e):
        now, kind = e["t"], e["kind"]
        proc, exe, ip = e.get("proc", ""), e.get("exe", ""), e.get("ip")
        a = self.incidents.get(proc)
        if a and not 0 <= now-a["t"] <= (7200 if kind == "flow" else 300):
            a = None
        if kind in ("traffic", "flow"):
            self.volume(e, a)
            if kind == "flow" and e["age"] >= 1800 and a:
                self.alert("periodic", 60, ["long-lived connection from an unusual process"], e, a["events"])
            return
        if kind == "listen":
            if not ipaddress.ip_address(e["local"]).is_loopback and not e.get("initial"):
                if a or (e["port"] < 1024 and e.get("euid", 0) != 0):
                    self.alert("network", 60, ["unexpected non-loopback listener"], e)
            return
        if not e.get("outgoing"):
            return
        peer = ipaddress.ip_address(ip)
        peer = getattr(peer, "ipv4_mapped", None) or peer
        if peer.is_loopback or peer.is_multicast or peer.is_unspecified:
            return
        identity = proc or ("pid", e.get("pid"), e.get("socket_uid"))
        if not e.get("initial") and (proc or e.get("pid")):
            self.burst(e, ("ports", identity, ip), 18, 30, "many destination ports", e["dport"])
            self.burst(e, ("connections", identity), 240, 30, "high connection rate")
        if not peer.is_global:
            return
        iface = e.get("interface")
        if (self.c["vpn_interfaces"] and iface and iface not in self.c["vpn_interfaces"]
                and not any(peer in net for net in self.exempts)):
            self.alert("vpn", 75, ["public peer with non-VPN local source address"], e,
                       key=iface, expected=self.c["vpn_interfaces"], inference="source address only")
        if not proc or not exe or (kind == "attempt" and not e.get("success")):
            return
        edge = "peer:%s:%s:%s" % (exe, ip, e["dport"])
        rare = not self.model.known(edge, now)
        if a:
            why = ["unusual execution followed by public connection", *a["why"]]
            if rare:
                why.append("unfamiliar peer edge")
            self.alert("chain", min(89, a["score"]+30+10*rare), why, e, a["events"],
                       key=exe, incident=a["id"])
            a["events"] = [*a["events"], evidence(e)][-6:]
            a["t"] = now
            self.recent.append((now, proc))
        if kind == "attempt":
            return
        key = exe, ip, e["dport"]
        times = self.pulses.get(key)
        if times is None:
            times = self.pulses.put(key, deque(maxlen=9))
        if not times or now-times[-1] > 2:
            times.append(now)
        periodic = False
        if len(times) == 9:
            gaps = [t-s for s, t in zip(times, list(times)[1:])]
            interval = statistics.mean(gaps)
            cv = statistics.pstdev(gaps)/interval
            periodic = 10 <= interval <= 3600 and cv < .08
            if periodic:
                self.alert("periodic", 78 if a else 45 if rare and e["dport"] not in (80, 443, 53) else 25,
                           ["low variation reconnect intervals"], e, mean_gap=round(interval, 1), cv=round(cv, 4))
        if not a and not periodic:
            self.model.observe(proc, edge, now)

    def volume(self, e, a):
        now = e["t"]
        tm = time.localtime(now)
        for metric in ("tx", "rx"):
            value = e[metric]/1048576
            limit = self.c[metric+"_mib"]
            key = "%s/%s/%s/%d/%d" % (e["kind"], e.get("exe") or e["interface"],
                                       metric, tm.tm_wday >= 5, tm.tm_hour//6)
            x = math.log1p(value/e["seconds"])
            z = self.model.anomaly(key, x)
            warm = now-self.model.created < self.c["learn_hours"]*3600
            if value >= limit or (value >= limit/8 and z > 8 and not warm):
                self.alert("volume", 80 if a else 55 if z >= 6 or value >= 4*limit else 30,
                           ["unusual "+metric+" volume"], e, robust_deviation=z)
            elif not a and z < 6:
                self.model.observe(e.get("proc", ""), key, now, x)

    def dns(self, e):
        if e["length"] < 32 or e["entropy"] < 4.0:
            return
        key = e["client"], e["zone"]
        q = self.zones.get(key)
        if q is None:
            q = self.zones.put(key, deque(maxlen=40))
        q.append((e["t"], e["label"]))
        count = len({label for t, label in q if 0 <= e["t"]-t <= 90})
        if count >= 16:
            self.alert("dns", 65, ["many distinct high-entropy DNS labels"], e,
                       key=key, unique=count, seconds=90)
