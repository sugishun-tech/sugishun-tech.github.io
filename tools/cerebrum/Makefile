VERSION := $(strip $(file <VERSION))
CXX ?= g++
PYTHON ?= python3
PREFIX ?= /usr/local
SOURCES := engine/main.cpp engine/board.cpp engine/eval.cpp engine/search.cpp
HEADERS := engine/board.hpp engine/eval.hpp engine/search.hpp
COMMON := -std=c++20 -pthread -Iengine -Wall -Wextra -Wpedantic -DCB_VERSION='"$(VERSION)"'
PORTABLE := -O3 -march=x86-64 -mtune=generic
SAN := -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie
export PYTHONPATH := $(CURDIR)/gui
export PYTHONDONTWRITEBYTECODE := 1
.DEFAULT_GOAL := all
.PHONY: all native clean install test audit asan
all: cerebrum
native: cerebrum-native
build:
	mkdir -p $@
cerebrum: $(SOURCES) $(HEADERS) VERSION Makefile | build
	$(CXX) $(COMMON) $(PORTABLE) $(SOURCES) -Wl,-Map,build/portable.map -o $@
cerebrum-native: $(SOURCES) $(HEADERS) VERSION Makefile | build
	$(CXX) $(COMMON) -O3 -march=native $(SOURCES) -Wl,-Map,build/native.map -o $@
build/rules: tests/rules.cpp engine/board.cpp engine/board.hpp Makefile | build
	$(CXX) $(COMMON) $(PORTABLE) tests/rules.cpp engine/board.cpp -o $@
asan: | build
	$(CXX) $(COMMON) $(SAN) $(SOURCES) -o build/cerebrum-asan
	$(CXX) $(COMMON) $(SAN) tests/rules.cpp engine/board.cpp -o build/rules-asan
	./build/rules-asan
	$(PYTHON) tests/integration.py ./build/cerebrum-asan
audit: cerebrum
	$(PYTHON) tools/audit.py
test: audit build/rules
	./build/rules
	$(PYTHON) tests/integration.py ./cerebrum
	$(PYTHON) tests/test_match.py
	$(PYTHON) tests/test_confirm.py
	$(PYTHON) learning/test_train.py
	bash tests/release.sh
install: cerebrum
	install -Dm755 cerebrum "$(DESTDIR)$(PREFIX)/bin/cerebrum"
clean:
	rm -rf build cerebrum cerebrum-native
.PHONY: test-gui
test-gui: cerebrum
	QT_QPA_PLATFORM=offscreen $(PYTHON) gui/test_engine.py ./cerebrum
	QT_QPA_PLATFORM=offscreen $(PYTHON) gui/test_history.py
	QT_QPA_PLATFORM=offscreen $(PYTHON) gui/test_gui.py ./cerebrum
	QT_QPA_PLATFORM=offscreen $(PYTHON) gui/test_pgn.py > build/pgn-replay.csv
