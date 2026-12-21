"""Reproduce the four isolated 0.9.0 experiments outside the release build."""
import argparse
import difflib
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("fit", type=Path, help="Output directory of the independent fitting run")
args = parser.parse_args()
scratch = Path("build/lab")
scratch.mkdir(parents=True, exist_ok=True)
original = Path("engine/search.cpp").read_text()
for name in ("A", "B", "AB", "L"):
    code = original
    if "A" in name:
        needle = "            score = -visit(child, ply+1, next_depth, -alpha-1, -alpha, branch);"
        assert code.count(needle) == 1
        code = code.replace(needle, """            bool reduce = ply && i >= 4 && depth >= 3 && !checked && !b.capture(m)
                       && !m.promo() && !child.check() && killer[ply] != m;
            stats.reduced += reduce;
            score = -visit(child, ply+1, next_depth-reduce, -alpha-1, -alpha, branch);
            if (!aborted && reduce && score > alpha)
                score = -visit(child, ply+1, next_depth, -alpha-1, -alpha, branch);""")
    if "B" in name:
        needle = "        int next_depth = depth - 1;"
        assert code.count(needle) == 1
        code = code.replace(needle, needle + """
        // A single checking extension in the last layer of a forcing line.
        if (depth == 1 && !checked && child.check() && ply < stats.depth + 2)
            ++next_depth;""")
    source = scratch / (name + ".cpp")
    source.write_text(code)
    diff = difflib.unified_diff(original.splitlines(True), code.splitlines(True),
                                "a/engine/search.cpp", "b/engine/search.cpp", n=0)
    (scratch / (name + ".patch")).write_text("".join(diff))
    subprocess.run(["g++", "-std=c++20", "-pthread", "-Iengine", "-Wall", "-Wextra",
                    "-Wpedantic", '-DCB_VERSION="' + Path("VERSION").read_text().strip() + '"',
                    "-O3", "-march=native", "engine/main.cpp", "engine/board.cpp",
                    args.fit / "eval.cpp" if name == "L" else "engine/eval.cpp",
                    "engine/search.cpp" if name == "L" else source, "-o", scratch / name],
                   check=True)
