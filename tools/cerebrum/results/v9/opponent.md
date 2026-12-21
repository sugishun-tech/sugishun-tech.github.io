# External opponent verification

On 2026-12-20 the [official latest release endpoint](https://api.github.com/repos/official-stockfish/Stockfish/releases/latest)
returned [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19),
release ID 383180572, published 2026-09-05 08:33:17 UTC. Both draft and prerelease were false.
The [sf_19 tag](https://api.github.com/repos/official-stockfish/Stockfish/git/ref/tags/sf_19)
pointed directly to commit `edb0d9db6731067ec50ce619ff372b463bc4dd5d`.

The [official Linux x86-64 archive](https://github.com/official-stockfish/Stockfish/releases/download/sf_19/stockfish-linux-x86-64-universal.tar.gz)
was the only Linux x86-64 asset listed. The universal executable selects the CPU implementation automatically.
The downloaded archive matched the SHA-256 digest published in GitHub's release metadata.
Only the executable was extracted, outside the project. The test used its embedded evaluation network.
A separate `export_net nn-1a298aa575a0.nnue` run supplied its digest. The temporary copy was deleted.
No executable, network or opponent code is distributed with this repository.

| Object | SHA-256 |
| --- | --- |
| Archive, 81,388,977 bytes | `9defc0d4e55d49c65a6d042f3e571a39fcea499ade6dbe741b53b8c65e03611f` |
| `stockfish/stockfish-linux-x86-64-universal` | `0f83d24cc46d2c66c60f16001af5444873bc112b7d028594513426894c12da19` |
| `nn-1a298aa575a0.nnue` | `1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2` |

## Launch probe

Debian 13.7 amd64, Linux 6.18.64. The VM reported AMD EPYC 9V74, AVX-512 VNNI and nine available logical CPUs (0–8).
The command `taskset -c 4 ./sf19` pinned this probe to logical CPU 4.
The protocol input was as follows. The final quit followed the completed depth-three search.

```text
uci
compiler
setoption name Threads value 1
setoption name Hash value 256
setoption name Skill Level value 20
setoption name UCI_LimitStrength value false
setoption name Ponder value false
setoption name MultiPV value 1
isready
ucinewgame
position startpos
go depth 3
quit
```

The following output excerpts retain configuration and startup information. The network dimensions, evaluations and move lines are omitted.

```text
id name Stockfish 19
id author the Stockfish developers (see AUTHORS file)
option name Threads type spin default 1 min 1 max 1024
option name Hash type spin default 16 min 1 max 33554432
option name Ponder type check default false
option name MultiPV type spin default 1 min 1 max 256
option name Skill Level type spin default 20 min 0 max 20
option name Move Overhead type spin default 10 min 0 max 5000
option name nodestime type spin default 0 min 0 max 10000
option name UCI_Chess960 type check default false
option name UCI_LimitStrength type check default false
option name SyzygyPath type string default <empty>
option name EvalFile type string default nn-1a298aa575a0.nnue
uciok
Compiled by                : g++ (GNUC) 15.2.0 on Linux
Compilation architecture   : x86-64-avx512icl
Compilation settings       : 64bit AVX512ICL VNNI AVX512 BMI2 AVX2 SSE41 SSSE3 SSE2 POPCNT
info string Using 1 thread
readyok
info string Available processors: 4
info string Using 1 thread
info string NNUE evaluation using nn-1a298aa575a0.nnue [...]
info string Network replica 1: Local memory. Shared memory not supported by the OS. Local allocation fallback.
```

The engine returned a legal move and reported one principal variation at each depth. No option errors appeared.
SyzygyPath retained its empty default. The engine advertised one network and confirmed its use during search.
UCI provides no general readback of effective option values. The evidence for Hash, Skill Level, Ponder and strength limiting consists of the advertised ranges, submitted commands and readiness response.
The probe establishes startup compatibility only. Match records must separately establish the options, clocks and CPU assignments used in play.
This virtualized environment gives no guarantee of exclusive physical cores.
