import argparse
import fcntl
import ipaddress
import json
import os
import subprocess
import sys
import time

from . import __version__
from .common import (CONFIG, STATE, LEVELS, RULES, atomic, encoded, load_config, local_account,
                     pinned, regular, validate, DEFAULT)
from .engine import Engine
from .journal import records, human, parse_date
from .service import serve, lock, check_folder


def parse(argv):
    p = argparse.ArgumentParser(prog="sumiwatch")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--config", default=CONFIG)
    p.add_argument("--state", default=STATE)
    sub = p.add_subparsers(dest="cmd", required=True)
    for cmd in ("start", "stop", "status", "restart", "reload", "check", "doctor", "test", "baseline"):
        sub.add_parser(cmd)
    sub.add_parser("reset").add_argument("--yes", action="store_true", required=True)
    sub.add_parser("run").add_argument("--seconds", type=int, default=0)
    for cmd, operations in (("allow", ("list", "add", "remove")), ("rules", ("list", "enable", "disable"))):
        q = sub.add_parser(cmd)
        q.add_argument("op", choices=operations, default="list", nargs="?")
        q.add_argument("item", nargs="?")
    for cmd in ("alerts", "history", "health", "events"):
        q = sub.add_parser(cmd)
        q.add_argument("-f", "--follow", action="store_true")
        q.add_argument("--json", action="store_true")
        q.add_argument("--since", type=parse_date, default=0)
        q.add_argument("--until", type=parse_date, default=1e11)
        q.add_argument("--min", choices=LEVELS, default="INFO")
        q.add_argument("--pid", type=int)
        q.add_argument("--proc")
        q.add_argument("--ip", type=ipaddress.ip_address)
        q.add_argument("--incident")
    return p.parse_args(argv)


def filtered(obj, a):
    def match(r):
        return (type(r) is dict and (a.pid is None or r.get("pid") == a.pid) and
                (not a.proc or r.get("proc") == a.proc) and
                (not a.ip or r.get("ip") == str(a.ip)))
    links = obj.get("related", [])
    return (a.since <= obj["t"] <= a.until and (not a.incident or a.incident == obj.get("incident"))
            and LEVELS.index(obj.get("severity", "INFO")) >= LEVELS.index(a.min)
            and (match(obj) or (type(links) is list and any(map(match, links)))))


def show(a, uid):
    streams = ("events", "alerts") if a.cmd == "history" else (a.cmd,)
    if a.follow and a.cmd == "history":
        raise ValueError("use events -f or alerts -f")
    for stream in streams:
        for obj in records(a.state, stream, uid, a.follow):
            if filtered(obj, a):
                print(encoded(obj).decode() if a.json else human(obj), flush=a.follow)


def edit(a):
    folder = os.path.dirname(os.path.abspath(a.config))
    with pinned(folder) as parent:
        guard = os.open(".", os.O_RDONLY | os.O_DIRECTORY, dir_fd=parent)
    try:
        fcntl.flock(guard, fcntl.LOCK_EX)
        c = load_config(a.config)
        key = "disabled" if a.cmd == "rules" else "allow"
        if a.op == "list":
            if key == "disabled":
                for k, v in RULES.items():
                    print(k, "off" if k in c[key] else "on", v)
            else:
                print(json.dumps(c[key], indent=2))
            return
        if not a.item:
            raise ValueError("missing item")
        if a.op in ("add", "disable"):
            c[key] = sorted(set(c[key]+[a.item]))
        else:
            c[key].remove(a.item)
        buf = (json.dumps(validate(c), indent=2)+"\n").encode()
        if len(buf) > 65536:
            raise ValueError("too large")
        atomic(folder, os.path.basename(a.config), buf)
        print("Saved. Run sumiwatch reload to apply.")
    finally:
        os.close(guard)


def demo():
    found = []
    e = Engine(DEFAULT, None, lambda k, r: found.append(r) if k == "alerts" else None, print)
    p = dict(proc="demo:123:1", pid=123, exe="/tmp/demo-fixture", uid=1000, euid=1000,
             ancestors=[["demo:99:1", "/usr/bin/firefox-esr"]])
    e.accept("exec", **p)
    e.accept("connect", **p, ip="8.8.8.8", dport=443, outgoing=True)
    e.accept("file", path="/home/demo/.config/autostart/example.desktop", after=None)
    for item in found:
        print(human(item))
    return int(not any(r["severity"] == "CRITICAL" for r in found))


def doctor(cfg):
    from .files import LIBC
    from .network import diag_rows, interfaces
    from .process import parse_stat, read
    ok = True
    def notify(key):
        print("limited", key)
    for key, test in (("procfs", lambda: parse_stat(read("/proc/self/stat"))),
                      ("interfaces", lambda: interfaces(notify)),
                      ("sock_diag", lambda: next(diag_rows("tcp", 8192), None)),
                      ("inotify", lambda: os.close(LIBC.inotify_init1(os.O_CLOEXEC)))):
        try:
            test()
            print("ok", key)
        except (OSError, ValueError, OverflowError):
            notify(key)
            if key == "procfs":
                ok = False
    for k in ("dnsmasq_log", "audit_log"):
        if cfg[k]:
            with pinned(os.path.dirname(cfg[k])) as d, regular(d, os.path.basename(cfg[k]), os.geteuid()):
                print("ok", k)
        else:
            print("off", k)
    print("uid", os.getuid(), "See health for service capabilities and drops.")
    return int(not ok)


def dispatch(a):
    if a.cmd == "test":
        return demo()
    if not os.geteuid() and (a.config != CONFIG or a.state != STATE):
        raise PermissionError("root requires installed paths")
    if a.cmd in ("start", "restart", "stop", "status", "reload"):
        if a.config != CONFIG or a.state != STATE:
            raise ValueError("system service uses installed paths")
        if a.cmd not in ("stop", "status"):
            load_config(a.config)
        op = "restart" if a.cmd == "reload" else a.cmd
        return subprocess.run(["/usr/bin/systemctl", "--no-pager", op, "sumiwatch.service"],
                              env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C.UTF-8"}).returncode
    if a.cmd in ("rules", "allow"):
        return edit(a)
    if a.cmd in ("baseline", "reset", "alerts", "history", "events", "health"):
        config = load_config(a.config) if a.cmd in ("baseline", "reset") else None
        uid, gid = local_account() if not os.geteuid() else (os.getuid(), os.getgid())
        if not os.geteuid():
            os.setgroups([])
            os.setgid(gid)
            os.setuid(uid)
        check_folder(a.state, uid)
        if a.cmd == "reset":
            guard = lock(a.state)
            try:
                from .model import Model
                model = Model(a.state, config, print)
                if model.frozen:
                    raise ValueError("unknown model version")
                model.rates.clear()
                model.edges.clear()
                model.created = time.time()
                model.changed = True
                model.save()
            finally:
                os.close(guard)
        elif a.cmd == "baseline":
            from .model import Model
            m = Model(a.state, config, print)
            print(json.dumps(dict(created=m.created, learned_edges=sum(v[0] >= 3 for v in m.edges.values()),
                                  edges=len(m.edges), metrics=len(m.rates), files=len(m.files),
                                  samples=sum(v[0] for v in m.rates.values()), frozen=m.frozen)))
        else:
            return show(a, uid)
        return
    c = load_config(a.config)
    if a.cmd == "check":
        print("OK schema 1")
    elif a.cmd == "doctor":
        return doctor(c)
    elif a.cmd == "run":
        return serve(c, a.state, a.seconds)


def main(argv=None):
    try:
        return dispatch(parse(argv)) or 0
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 1
    except (OSError, ValueError, RecursionError, OverflowError, KeyError) as err:
        label = type(err).__name__
        if isinstance(err, OSError):
            label += " errno="+str(err.errno)
        print("sumiwatch:", label, "check configuration, permissions and service status", file=sys.stderr)
        return 2
