# ed

The Unix `ed` line editor, ported from Minix to OS-9 Level One.
It fits the Level One memory space, does not depend on terminal control
sequences, and can read editing instructions from a script.

## Building

The shared C sources build with C3, CMOC, LLVM and VBCC. Python 3 and the
selected compiler/assembler/linker must be installed.

```sh
make COMPILER=c3       # default; C3 and LWTOOLS on PATH, C3BASE set
make COMPILER=cmoc     # CMOC_OS9_DIR points to a built nitros9-c-libs tree
make COMPILER=llvm     # configure the OS-9 LLVM environment below
make vbcc             # shared VBCC build configuration
```

LLVM requires `LLVM_CC` pointing to OS-9 mc6809 clang, `LLVM_SYSROOT` pointing
to the picolibc installation, and `LLVM_OS9_COMPAT_ROOT` pointing to
`nitros9-c-libs/llvm`. Set `LLVM_OS9_COMPAT_LIB` to reuse an existing
compatibility archive; otherwise the builder builds it. See the
[VBCC setup](../build-support/vbcc/README.md) for that compiler's environment
and required toolchain fixes.

The command is copied to `ed`. Compiler-specific modules, metadata and logs
are in `build/out/<compiler>/Os/`. `make clean` removes generated output.
The native Microware build is still available with `make -f os9.mak`, or
with `shell compile`, `shell makelib`, and `shell makeed`. Those recipes now
include the shared command-input reader; they are not exercised by the
cross-compiler test suite.

## Input and output

Command scripts and text files accept CR, LF and CRLF line endings. Saved
files and diagnostic output use OS-9 CR endings. A file's unterminated final
line is retained with a warning and receives a CR when saved.

The line buffer supports 254 text bytes plus its internal newline and NUL.
Long file lines are truncated with a warning; overlong command/append input,
joined lines and substitutions are rejected safely. Binary NUL bytes in input
files are discarded; eighth-bit bytes are preserved unless `set noeightbit`
is selected. This is a text editor, not a binary editor.

## Runtime validation

The [test harnesses](tests/README.md) run 52 scripted cases per compiler,
including the original eight cases, and a live PTY workflow. Coverage includes
append/change/delete/join/move/copy, addresses and marks, global/inverse
commands, regular-expression classes and captures, substitution, file
read/write/append, malformed commands, boundary lengths, eight-bit handling,
and dirty-buffer warnings. Saved bytes and redirected output are compared
exactly across all four compilers.

Interactive tests cover save/reopen, invalid-command recovery, quit warnings,
forced quit, two SIGINT/longjmp recoveries, and unchanged stdout terminal
options. The LLVM compatibility path explicitly uses OS-9 interrupt number 3;
it does not depend on the host libc's POSIX `SIGINT` value.

Regex bitmaps are initialized before use, and invalid patterns release their
partial allocations. Options use numeric selectors rather than initialized
pointers to external globals, avoiding C3's code/data relocation ambiguity.
The former VBCC-only source fixes live in these shared sources.

Tests use native emulation. Physical terminals, disk-full conditions and
exhaustive out-of-memory fault injection are not covered. The Level 2 build
check limits code plus initial data to seven application blocks; heap use
still depends on the file and patterns being edited.

[Recorded validation](build/validation.json) includes module sizes, hashes and
coverage limits.

| Compiler | Module bytes | Initial data bytes |
| --- | ---: | ---: |
| C3 | 16425 | 6410 |
| CMOC | 18947 | 5957 |
| LLVM | 27071 | 8150 |
| VBCC | 20027 | 3620 |
