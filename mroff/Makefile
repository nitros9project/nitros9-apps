COMPILER ?= c3
OPT ?= Os
ifneq ($(filter vbcc,$(MAKECMDGOALS)),)
COMPILER := vbcc
endif

.PHONY: all build vbcc clean
all: build
	cp build/out/$(COMPILER)/$(OPT)/mroff mroff/mroff
	cp build/out/$(COMPILER)/$(OPT)/man man/man

build:
	python3 build/build.py --compiler $(COMPILER) --opt $(OPT)

vbcc: all

clean:
	python3 -c 'from pathlib import Path; import shutil; shutil.rmtree("build/out", ignore_errors=True); [Path(n).unlink(missing_ok=True) for n in ("mroff/mroff", "man/man")]'
