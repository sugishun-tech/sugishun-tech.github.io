import contextlib
import io
import json
import os
from pathlib import Path
import random
import socket
import stat
import struct
import tempfile
import time
import unittest
from unittest.mock import patch

from sumiwatch.common import DEFAULT, Cache, load_config, token, validate, regular, pinned
from sumiwatch.engine import Engine
from sumiwatch.files import Files, signature, unpack_inotify
from sumiwatch.model import Model
from sumiwatch.journal import Journal, records, human
from sumiwatch.network import interfaces, Network, diag_row, endpoint, proc_rows
from sumiwatch.process import Processes, decode_cn, parse_stat, read
from sumiwatch.feeds import Feed, dns, sockaddr
from sumiwatch.service import Sensor
from sumiwatch.cli import main


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.config = self.dir/"config"
        self.config.write_text("{}")
        self.out, self.issues, self.items = [], [], []
        self.engine = Engine(DEFAULT, None, self.write, self.issues.append)
        self.p = dict(pid=100, proc="boot:100:1", exe="/usr/bin/python3", uid=1000, euid=1000)
        self.ps = Processes(DEFAULT, self.emit, self.issues.append)

    def emit(self, name, **data):
        self.items.append((name, data))

    def write(self, stream, row):
        if stream == "alerts":
            self.out.append(row)

    def cli(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = main(["--state", str(self.dir), "--config", str(self.config), *args])
        return code, buf.getvalue()


class Rules(Base):
    def test_chain(self):
        t = time.time()
        p = self.p | dict(exe="/tmp/fixture", ancestors=[["b", "/usr/bin/firefox-esr"]])
        self.engine.accept("stage", path_id=token(p["exe"]), t=t)
        self.engine.accept("exec", t=t+1, **p)
        self.engine.accept("connect", outgoing=True, t=t+3, ip="8.8.8.8", dport=443, **p)
        self.engine.accept("file", path="/etc/systemd/system/example.service", after=None, t=t+4)
        self.assertEqual([r["severity"] for r in self.out], ["HIGH", "HIGH", "CRITICAL"])
        self.assertEqual(len({r["incident"] for r in self.out}), 1)
        self.assertIn("unknown", self.out[-1]["link"])
        self.assertEqual([r["kind"] for r in self.out[-1]["related"]], ["stage", "exec", "connect"])

    def test_no_correlation_after_window_or_reuse(self):
        p = self.p | dict(exe="/memfd:fixture (deleted)")
        self.engine.accept("exec", **p, t=100)
        self.engine.accept("connect", **(p | dict(proc="new")), ip="9.9.9.9", dport=5, outgoing=True, t=101)
        self.engine.accept("connect", **p, ip="9.9.9.9", dport=5, outgoing=True, t=501)
        self.assertEqual(len(self.out), 1)

    def test_privilege(self):
        self.engine.accept("identity", **(self.p | dict(euid=0)), previous=dict(euid=1000))
        self.assertEqual(self.out[0]["rule"], "privilege")

    def test_caps(self):
        self.engine.accept("identity", **self.p, previous=dict(caps=0), caps=1<<19)
        self.assertEqual(self.out[0]["score"], 80)

    def test_scan(self):
        for i in range(20):
            self.engine.accept("connect", ip="10.1.2.3", dport=i+1, outgoing=True, **self.p)
        self.assertEqual(self.out[0]["rule"], "scan")

    def test_periodic(self):
        for i in range(9):
            self.engine.accept("connect", ip="8.8.8.8", dport=4444, outgoing=True, t=500+i*30, **self.p)
        self.assertEqual(self.out[0]["rule"], "periodic")

    def test_healthy_browsing_unknown_not_alert(self):
        for i in range(100):
            self.engine.accept("connect", **self.p, ip="8.8.8."+str(i), dport=443, outgoing=True)
        self.assertFalse(self.out)

    def test_vpn(self):
        self.engine.c = DEFAULT | dict(vpn_interfaces=["wg0"])
        for dev in ("wg0", "", "eth0"):
            self.engine.accept("connect", ip="2606:4700:4700::1111", dport=443, interface=dev,
                               outgoing=True, **self.p)
        self.assertEqual([r["rule"] for r in self.out], ["vpn"])

    def test_volume(self):
        self.engine.accept("traffic", interface="eth0", seconds=4, tx=600*2**20, rx=1)
        self.assertEqual(self.out[0]["rule"], "volume")

    def test_dedup_and_allow(self):
        self.engine.c = DEFAULT | dict(allow=[self.p["exe"]])
        for _ in range(10):
            self.engine.accept("access", op="writevm", success=True, **self.p)
        self.assertEqual(len(self.out), 1)
        self.assertEqual(self.engine.suppressed["access"], 9)

    def test_policy(self):
        self.engine.c = DEFAULT | dict(disabled=["access"])
        self.engine.accept("access", op="writevm", success=True, **self.p)
        self.assertFalse(self.out)

    def test_binary_modified(self):
        self.engine.accept("file", path="/usr/bin/demo", before=None, after=[0o104755]+[0]*9, package=True)
        self.assertGreaterEqual(self.out[0]["score"], 80)

    def test_package(self):
        self.engine.accept("file", path="/usr/bin/demo", before=None, after=[0o100755]+[0]*9, package=True)
        self.assertFalse(self.out)

    def test_dns(self):
        rng = random.Random(1)
        for i in range(25):
            label = "".join(rng.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=48))
            data = dns(("query[A] "+label+".example.org from ::1").encode())
            self.engine.accept("dns", **data)
        self.assertEqual(self.out[0]["rule"], "dns")
        self.assertNotIn("example.org", str(self.out))

    def test_docker_bridge(self):
        self.engine.accept("route", added=["docker0", "veth1"], removed=[])
        self.engine.accept("connect", **self.p, ip="172.17.0.2", dport=8080, outgoing=True, interface="docker0")
        self.assertFalse(self.out)


class Store(Base):
    def test_cache(self):
        c = Cache(2)
        for i in range(10):
            c.put(i, i)
        self.assertEqual(list(c), [8, 9])

    def test_staging(self):
        m = self.engine.model
        m.observe("p", "key", 10000)
        m.commit(10179)
        self.assertFalse(m.edges)
        m.veto("p", 10100)
        m.commit(10200)
        self.assertFalse(m.edges)
        for i in range(3):
            m.observe("q", "key", 15000+i*1300)
            m.commit(15200+i*1300)
        self.assertTrue(m.known("key", 20000))

    def test_rate_clipping(self):
        m = self.engine.model
        for i in range(30):
            m.observe("", "v", 1000+i*200, 1)
            m.commit(1180+i*200)
        self.assertGreater(m.anomaly("v", 10), 8)
        m.observe("", "v", 12000, 1000)
        m.commit(12200)
        self.assertLess(m.rates[token("v")][1], 1.1)

    def test_state(self):
        m = Model(self.dir, DEFAULT, self.issues.append)
        m.edges.put(token("k"), [4, 2000])
        m.save()
        self.assertTrue(Model(self.dir, DEFAULT, self.issues.append).known("k", 2300))
        self.assertEqual(self.cli("reset", "--yes")[0], 0)
        self.assertFalse(Model(self.dir, DEFAULT, self.issues.append).known("k", 2300))

    def test_bad_state(self):
        for value in ('{"version":99}', '{"version":1,"created":NaN}', "null", "[]", "{", "["*2000):
            (self.dir/"model.json").write_text(value)
            self.assertFalse(Model(self.dir, DEFAULT, self.issues.append).edges)
        self.assertEqual(len(self.issues), 6)

    def test_offline(self):
        self.engine.model.files = {"/etc/hosts": "x", "/etc/passwd": "a"}
        self.engine.accept("inventory", files={"/etc/hosts":"b"})
        self.engine.accept("inventory_end", partial=True)
        self.assertEqual(len(self.out), 1)
        self.assertIn("/etc/passwd", self.engine.model.files)

    def test_rotation(self):
        j = Journal(self.dir, DEFAULT | dict(events_per_second=10000, segment_kib=16, segments=3))
        for i in range(250):
            j.write("events", dict(t=time.time(), kind="exec", exe="a"*500, pid=i))
        j.close()
        self.assertEqual(len(list(self.dir.glob("events*"))), 3)
        self.assertLessEqual(sum(p.stat().st_size for p in self.dir.glob("events*")), 49152)
        self.assertEqual(list(records(self.dir, "events", os.getuid()))[-1]["pid"], 249)
        for p in self.dir.glob("events*"):
            os.utime(p, (1, 1))
        j.expire()
        self.assertFalse(list(self.dir.glob("events*")))

    def test_tail_corrupt(self):
        path = self.dir/"alerts.jsonl"
        path.write_bytes(b"bad\n"+b"["*4096+b"\n"+b"X"*32768+b"\n"+b"partial")
        path.chmod(0o600)
        j = Journal(self.dir, DEFAULT)
        j.write("alerts", dict(t=time.time(), pid=8, severity="HIGH", ip="::1", kind="exec"))
        j.close()
        code, data = self.cli("alerts", "--json", "--min", "HIGH", "--pid", "8", "--ip", "::1")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(data)["pid"], 8)

    def test_symlink(self):
        (self.dir/"events.jsonl").symlink_to(self.config)
        with contextlib.redirect_stderr(io.StringIO()):
            j = Journal(self.dir, DEFAULT)
            j.write("events", dict(t=1))
            j.close()
        self.assertEqual(self.config.read_text(), "{}")
        with self.assertRaises(OSError):
            load_config(self.dir/"events.jsonl")

    def test_exhausted_log(self):
        with contextlib.redirect_stderr(io.StringIO()):
            j = Journal(self.dir, DEFAULT)
            with patch.object(j, "open", side_effect=OSError(28, "full")):
                j.write("alerts", {"t": time.time()})
            self.assertEqual(j.errors["alerts_write_failure"], 1)
            j.write("alerts", {"t": time.time()})
            j.close()
        self.assertEqual(len(list(records(self.dir, "alerts", os.getuid()))), 1)

    def test_config(self):
        for value in ({"new":4}, {"proc_seconds":True}, {"net_seconds":float("nan")},
                      {"allow":["/tmp/a/../b"]}, {"disabled":["foo"]}, {"segments":1}):
            with self.assertRaises(ValueError):
                validate(value)
        self.config.write_text('{"version":1,"version":1}')
        self.assertEqual(self.cli("check")[0], 2)

    def test_management(self):
        self.assertEqual(self.cli("rules", "disable", "access")[0], 0)
        self.assertEqual(self.cli("allow", "add", "/usr/bin/test")[0], 0)
        self.assertEqual(load_config(self.config)["allow"], ["/usr/bin/test"])
        self.assertEqual(self.cli("allow", "remove", "/usr/bin/test")[0], 0)
        self.assertEqual(self.cli("rules", "enable", "access")[0], 0)
        self.assertEqual(self.cli("test")[0], 0)

    def test_escape(self):
        self.assertNotIn("\033", human(dict(path="\033[2J\n")))


class Linux(Base):
    def test_stat(self):
        statbuf = read("/proc/self/stat")
        self.assertEqual(parse_stat(statbuf[:statbuf.index(b"(")]+b"(x )\ny"+statbuf[statbuf.rindex(b")"):])[0], "x )\ny")

    def test_pid_reuse(self):
        self.ps.one(os.getpid(), time.monotonic())
        self.ps.table[os.getpid()]["start"] -= 1
        self.assertFalse(self.ps.alive(os.getpid()))
        self.ps.one(os.getpid(), time.monotonic())
        self.assertEqual([k for k, _ in self.items][-2:], ["exit", "exec"])

    def test_cn(self):
        buf = bytearray(76)
        struct.pack_into("=IH", buf, 0, 76, 3)
        struct.pack_into("=IIIIH", buf, 16, 1, 1, 42, 0, 40)
        struct.pack_into("=IIQIIII", buf, 36, 1, 3, 1000, 3, 3, 4, 4)
        self.assertEqual(decode_cn(buf), (1, 3, 42, 1000, 4, 3))
        self.ps.cn(buf)
        struct.pack_into("=IIQII", buf, 36, 0x80000000, 3, 6000000, 4, 4)
        self.ps.cn(buf)
        self.assertEqual(self.items[-1][0], "short")

    def test_diag(self):
        buf = bytearray(212)
        buf[0] = 10
        struct.pack_into("!HH", buf, 4, 123, 443)
        buf[24:40] = socket.inet_pton(10, "2001:db8::4")
        struct.pack_into("=HH", buf, 72, 140, 2)
        struct.pack_into("=QQ", buf, 196, 321, 456)
        row = diag_row(buf, "tcp")
        self.assertEqual((row["ip"], row["acked"], row["received"]), ("2001:db8::4", 321, 456))

    def test_audit(self):
        f = Feed("", "audit", self.ps, self.emit, self.issues.append, lambda path: True)
        for typ, body in ((b"SYSCALL", b'arch=c000003e syscall=42 pid=1234567 ppid=50 uid=1000 exe="/bin/app" success=yes a0=secret'),
                          (b"SOCKADDR", b"saddr=020001bb08080808"), (b"EOE", b"")):
            f.parse(b"type="+typ+b" msg=audit(1.2:1): "+body, 10)
        self.assertEqual(self.items[0][1]["dport"], 443)
        self.assertNotIn("secret", str(self.items))

    def test_tail_rotation(self):
        path = self.dir/"dns"
        path.touch()
        f = Feed(str(path), "dnsmasq", self.ps, self.emit, self.issues.append, lambda p: False)
        self.addCleanup(f.close)
        f.poll(1)
        path.write_bytes(b"query[A] hidden.example from 127.0.0.1\n")
        f.poll(3)
        path.rename(self.dir/"old")
        path.write_bytes(b"query[AAAA] hidden.example from ::1\n")
        f.poll(5)
        self.assertEqual(len(self.items), 2)
        self.assertNotIn("hidden", str(self.items))

    def test_sock(self):
        for af, ip in ((2,"127.0.0.1"), (10,"::1")):
            for typ in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
                with self.subTest(af=af, typ=typ), socket.socket(af, typ) as s, socket.socket(af, typ) as c:
                    s.bind((ip, 0))
                    if typ == 1:
                        s.listen()
                    c.connect(s.getsockname())
                    self.ps.scan()
                    net = Network(DEFAULT | dict(sock_diag=False), self.ps, self.emit, self.issues.append)
                    net.scan(time.monotonic())
                    self.assertTrue(any(k == "connect" and r.get("pid") == os.getpid()
                                        and r["ip"] == ip and r["dport"] == s.getsockname()[1] for k, r in self.items))
                    self.items.clear()

    def test_inotify(self):
        base = self.dir/"tree"
        base.mkdir()
        f = Files(DEFAULT | dict(watch_defaults=False, watch_extra=[str(base)]), self.emit, self.issues.append)
        self.addCleanup(f.close)
        f.step(time.monotonic())
        self.assertGreaterEqual(f.fd, 0)
        target = base/"app"
        self.config.rename(target)
        f.drain()
        target.chmod(0o750)
        f.drain()
        target.unlink()
        f.drain()
        self.assertEqual([v["action"] for k, v in self.items if k=="file"], ["create", "modify", "delete"])

    def test_symlink_and_fifo(self):
        (self.dir/"link").symlink_to(self.config)
        os.mkfifo(self.dir/"pipe")
        with pinned(self.dir) as d:
            self.assertTrue(stat.S_ISLNK(signature(d, "link", 123)[0]))
            self.assertTrue(stat.S_ISFIFO(signature(d, "pipe", 123)[0]))
            for name in ("link", "pipe"):
                with self.assertRaises(PermissionError):
                    regular(d, name)

    def test_inotify_fallback(self):
        with patch("sumiwatch.files.LIBC.inotify_init1", return_value=-1):
            f = Files(DEFAULT | dict(watch_defaults=False, watch_extra=[str(self.dir)]), self.emit, self.issues.append)
            f.step(10)
            self.config.write_text("new")
            f.step(99999)
            self.assertEqual(self.items[-1][1]["source"], "rescan")
            f.close()

    def test_fuzz(self):
        rng = random.Random(443)
        for _ in range(5000):
            b = rng.randbytes(rng.randrange(513))
            for fun in (decode_cn, lambda x: diag_row(x, "tcp"), parse_stat, lambda x: list(unpack_inotify(x)), dns):
                try:
                    fun(b)
                except (ValueError, IndexError, struct.error, OSError, OverflowError):
                    pass
