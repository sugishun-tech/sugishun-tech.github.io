# cerebrum

A standard-chess UCI engine and Japanese Kifu Chess board for Debian 13 amd64.
The independent 0.9.1 engine builds offline and uses no evaluation download.
It plays substantially more weakly than the retired 0.8.x engine.

Build and try a search from the source directory.

```sh
sudo apt install build-essential
make
./cerebrum go depth 6
```

For the desktop board, run the following commands. You play White by default.
Use 担当を交換 to change sides.

```sh
sudo apt install python3-pyqt5 python3-pyqt5.qtsvg fonts-noto-cjk
/usr/bin/python3 gui/kifu.py
```

[Packages, usage, tests and match results](docs/README.md)
