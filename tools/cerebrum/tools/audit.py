# SPDX-License-Identifier: GPL-3.0-only
"""Verify the small, closed release input set and inspect the linked ELF."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile


def require(ok, message):
    if not ok:
        raise SystemExit("Origin check failed: " + message)


def run(*args):
    return subprocess.check_output(args, text=True)


engine = Path("engine")
sources = {engine / f"{s}.cpp" for s in ("main", "board", "search", "eval")}
headers = {engine / f"{s}.hpp" for s in ("board", "search", "eval")}
require(set(engine.iterdir()) == sources | headers, "undeclared playing module")
allowed = sources | headers | {Path("Makefile"), Path("VERSION")}
verified = set()
for line in Path("docs/origin.sha256").read_text().splitlines():
    sha, name = line.split("  ", 1)
    p = Path(name)
    require(p in allowed and p.is_file() and not p.is_symlink(), name)
    require(hashlib.sha256(p.read_bytes()).hexdigest() == sha, name + " changed")
    verified.add(p)
require(verified == allowed, "incomplete source ledger")
for name in ("src", "scripts/network.sh", "network.sha256", "config.toml"):
    require(not Path(name).exists(), "retired path " + name)
for p in Path(".").rglob("*"):
    if ".git" in p.parts or p.is_dir():
        continue
    require(p.suffix.lower() not in {".nnue", ".pt", ".onnx", ".safetensors", ".pkl",
            ".ckpt", ".rtbw", ".rtbz", ".weights", ".bin", ".npy", ".npz"},
            "undeclared weights, table or data " + str(p))
    if p.parts[0] in ("dist", "build") or p.name in {"cerebrum", "cerebrum-native"} and len(p.parts)==1:
        continue
    require(not p.is_symlink(), "unexpected symlink " + str(p))
    with p.open("rb") as stream:
        require(stream.read(4) != b"\x7fELF", "undeclared executable " + str(p))
for p in sources | headers:
    code = p.read_text()
    for inc in re.findall(r'^\s*#\s*include\s*["<]([^">]+)', code, re.M):
        require(engine/inc in headers or re.fullmatch(r"[a-z_0-9]+", inc), "foreign include " + inc)
    require(not re.search(r"stockfish|cfish|syzygy|nnue|incbin|fstream|system\s*\(|popen|dlopen",
                          code, re.I), "foreign dependency " + str(p))
loads = [line.split()[-1] for line in Path("build/portable.map").read_text().splitlines()
         if line.startswith("LOAD ")]
objects = [s for s in loads if s.endswith(".o") and not Path(s).name.startswith(("crt","Scrt"))]
require(len(objects)==4, "unexpected link inputs")
for s in set(loads)-set(objects):
    require(re.fullmatch(r"(S?crt\w*\.o|lib(std[c+]+|gcc(_s)?|m(vec)?|pthread|c(_nonshared)?)\..+|ld-linux-.+)",
                         Path(s).name), "unrecognized linker input " + s)
deps = set(re.findall(r"NEEDED.*?\[([^]]+)\]", run("readelf","-d","cerebrum")))
require(deps <= {"libc.so.6","libm.so.6","libstdc++.so.6","libgcc_s.so.1"} and deps,
        "unknown runtime dependency")
symbols = run("nm","-u","cerebrum")
require(not re.search(r"\b(open(at)?|fopen|fork|system|exec\w*|posix_spawn\w*|popen|dlopen|connect|socket)@",
                      symbols), "file, subprocess or network import")
with tempfile.TemporaryDirectory() as tmp:
    output = subprocess.check_output([str(Path("cerebrum").resolve()), "go", "depth", "2"],
                                     cwd=tmp, env={"PATH":"", "HOME":tmp}, text=True, timeout=10)
    require("bestmove " in output and not list(Path(tmp).iterdir()), "isolated play")
print("PASS closed engine sources, link map, isolated play and runtime libraries", sorted(deps))
