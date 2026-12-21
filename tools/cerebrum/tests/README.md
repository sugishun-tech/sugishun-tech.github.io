# Regression and packaging checks

Run from the [source root](../README.md) with Debian's Python 3.11 or newer
and the dependencies in [distribution](../docs/distribution.md). The test
driver uses the bundled chess module. The engine itself has no such dependency.

```sh
make test test-gui PYTHON=/usr/bin/python3
make native
python3 tests/integration.py ./cerebrum-native
make asan
```

| Test | Coverage |
| --- | --- |
| [Native board](rules.cpp) | Six perft positions, seeded games, board copies, independent FEN reconstruction, keys, EP pins, rights, ordered tactical subsets, pawn mobility witnesses, promotions, draw material and terminal states |
| [Black-box UCI](integration.py) | Empty runtime directory, 1,024 random differential positions, legal move sets, SAN and Japanese PGN, complete game, draw clocks, repetitions, simultaneous stops, EOF, mixed time limits and short clocks |
| [Development manager](test_match.py) | Worker reuse, concurrent paired colors, clocks, CPU placement, paired accounting and cleanup |
| [Confirmation manager](test_confirm.py) | Rejected overlaps, manifest, resume, corrupt records, exact gates and cluster resampling |
| [Independent trainer](../learning/test_train.py) | Replay, feature parity, optimizer totals, duplicates, held-out split and recorded trace hashes |
| [Release](release.sh) | Numeric tag and source checks, input hashes, unexpected engine, model and source rejection |
| [Installed files](packages.sh) | Isolated root only, both installed paths, coexistence, switching, upgrade and purge |

The [Qt tests](../gui/test_gui.py) use the offscreen platform. The engine
adapter tests exercise broken and delayed clients. The history and PGN tests
replay archived records. Test files and chess oracles never enter engine
linkage. The [learning checks](../docs/learning.md) are separately runnable.

The sanitizer target writes isolated executables under build/. If ptrace
prevents LeakSanitizer from starting, run
`ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 make asan`
and report that leak detection remains outstanding. To check a real match use
`PYTHONPATH=gui python3 tools/check_matches.py results/v9/guard --clocks`.
