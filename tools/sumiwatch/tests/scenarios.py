"""Deterministic labeled event replays, including hard negative and missed cases."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sumiwatch.common import DEFAULT, token
from sumiwatch.engine import Engine
from sumiwatch.feeds import dns

now = 1797297600
P = dict(pid=8001, proc="boot:8001:1", exe="/usr/bin/firefox-esr", uid=1000, euid=1000)
web = dict(ip="8.8.8.8", dport=443, outgoing=True)
browser = [["boot:301:1", P["exe"]]]
vpn = dict(vpn_interfaces=["wg0"])


def event(kind, **data):
    return (kind, data)


def proc(kind="exec", **data):
    return event(kind, **(P | data))


def net(**data):
    return proc("connect", **(web | data))


def file(path, **data):
    return event("file", path=path, before=None, after=[0o100644, 0, 0, 0, 0, 12, 0, 0, "", ""], **data)


def cases():
    yield 1, "staged browser chain", {}, [event("stage", path_id=token("/tmp/demo")),
        proc(exe="/tmp/demo", ancestors=browser), net(exe="/tmp/demo"), file("/etc/cron.d/demo")]
    yield 1, "memory executable", {}, [proc(exe="/memfd:fixture (deleted)")]
    yield 1, "unexpected UID", {}, [proc("identity", previous={"euid": 1000}, euid=0)]
    yield 1, "privileged capabilities", {}, [proc("identity", previous={"caps": 0}, caps=1<<19)]
    yield 1, "new SSH key", {}, [file("/home/example/.ssh/authorized_keys")]
    yield 1, "unexpected VPN source", vpn, [net(interface="eth0")]
    yield 1, "many ports", {}, [net(ip="10.0.0.2", dport=i+1) for i in range(20)]
    yield 1, "high TX", {}, [event("traffic", interface="eth0", seconds=4, tx=600*2**20, rx=100)]
    yield 1, "deceptive comm", {}, [proc(exe="/home/u/app", comm="sshd")]
    yield 1, "system preload change", {}, [file("/etc/ld.so.preload")]
    yield 1, "server shell", {}, [proc(exe="/bin/dash", ancestors=[["t", "/usr/sbin/nginx"]])]
    yield 1, "cross-process write", {}, [proc("access", op="writevm", success=True)]
    yield 1, "odd port periodic", {}, [net(dport=4545, t=now+i*60) for i in range(9)]
    rng = random.Random(111)
    queries = ["".join(rng.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=48)) for _ in range(19)]
    yield 1, "high entropy burst", {}, [event("dns", **dns(("query[A] "+x+".example.org from ::1").encode())) for x in queries]
    yield 1, "low-rate periodic HTTPS only", {}, [net(t=now+i*60) for i in range(9)]
    yield 1, "single trace only", {}, [proc("trace", actor_pid=90)]
    yield 1, "anonymous RWX alone", {}, [proc("mapping")]
    yield 0, "browser new peers", {}, [net(ip="8.8.4."+str(i+1)) for i in range(160)]
    yield 0, "browser content children", {}, [proc(ancestors=browser, comm="Web Content") for _ in range(64)]
    yield 0, "ordinary HTTPS reconnect", {}, [net(t=now+i*60) for i in range(9)]
    yield 0, "VPN source expected", vpn, [net(interface="wg0")]
    yield 0, "private bridge", vpn, [net(interface="docker0", ip="172.17.0.2")]
    yield 0, "new Python venv", {}, [proc(exe="/home/user/test/.venv/bin/python3")]
    yield 0, "test build temporary", {}, [proc(exe="/tmp/build/hello")]
    yield 0, "normal debugger", {}, [proc("trace", actor_pid=23)]
    yield 0, "scripted shell", {}, [proc(exe="/usr/bin/bash", ancestors=[["a", "/usr/bin/make"]])]
    yield 0, "normal updates", {}, [file("/usr/bin/example", package=True)]
    yield 0, "compiler load", {}, [proc("load", exe="/usr/bin/gcc", cpu=190, io_bps=0, rss=524288)]
    yield 0, "loopback dev server", {}, [proc("listen", local="127.0.0.1", port=8000)]
    yield 0, "normal package administration", {}, [proc("identity", exe="/usr/bin/sudo", previous={"euid":1000}, euid=0)]
    yield 0, "legitimate autostart install", {}, [file("/home/user/.config/autostart/calendar.desktop")]
    yield 0, "legitimate shell startup edit", {}, [file("/home/user/.bashrc")]
    yield 0, "normal DNS", {}, [event("dns", **dns(b"query[A] host.example.org from ::1")) for _ in range(220)]


def main():
    counts = {k: 0 for k in ("TP", "TN", "FP", "FN")}
    results = []
    for positive, label, overrides, sequence in cases():
        rows = []
        engine = Engine(DEFAULT | overrides, None, lambda k, e: rows.append(e) if k=="alerts" else None, print)
        engine.model.created = now
        for i, (kind, event_data) in enumerate(sequence):
            engine.accept(kind, **({"t": now+i*.1} | event_data))
        cls = ("T" if bool(rows)==bool(positive) else "F")+("P" if rows else "N")
        counts[cls] += 1
        results.append([label, cls, [r["rule"] for r in rows]])
    print(json.dumps(dict(counts=counts, scenarios=results), indent=2))


if __name__ == "__main__":
    main()
