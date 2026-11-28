# sort

A text sort for OS-9/6809. Input that does not fit in memory is sorted in
memory-sized runs, written to temporary files, and merged. The pending-run
table holds up to 256 runs; exceeding it reports a memory error and removes
the temporary files.

    sort [-rfnubv] [-t c] [-k f1[.c1][,f2[.c2]]]... [-o out] [-T dir]
         [-m size[k]] [file...]

With no files, or `-`, it reads standard input. The sorted lines go to
standard output, or to `-o out`, which may be one of the inputs.

| Option | Meaning |
|---|---|
| `-r` | reverse the order |
| `-f` | fold lower case to upper case when comparing |
| `-n` | compare as numbers: leading blanks, an optional `-`, digits and an optional `.fraction`, of any length |
| `-b` | ignore leading blanks in keys |
| `-u` | output only the first of each group of lines with equal keys |
| `-t c` | fields are separated by `c`; without it, a field is a run of blanks and the non-blanks after them |
| `-k f1[.c1][,f2[.c2]]` | sort on fields `f1` to `f2` (from 1), starting at character `c1` and ending at `c2`; several `-k` are compared in turn; without `f2` the key runs to the end of the line |
| `-o out` | write to `out` |
| `-T dir` | put temporary files in `dir` |
| `-m size` | use an arena of `size` bytes (`k` for 1024), to leave memory for other things |
| `-v` | report progress on standard error |

A program built with `cc1` splits its arguments at commas as well as spaces
(Microware's start-up code does), so give `-k` a key with a comma as a
separate, quoted argument: `-k "3,3"`. The c3 build does not split at
commas, so `-k3,3` works with it too.

The sort is stable: lines with equal keys keep their input order. Lines end
with a CR; a last line without one is still a line. The exit status is 0, or an
OS-9 error number so that the shell's message fits: 187 (illegal argument)
for a usage error, 207 (memory full) when the memory is too small for a
line, the error from a failed read or write (248 when a disk is full), or
the signal if `sort` is interrupted.

## Temporary files

Without `-T`, temporary files go in `/r0`, and if that cannot be used (it is
missing, unformatted or full) in the current data directory, with a message.
They are named `sort<pid>.<n>` and are deleted when `sort` finishes, fails
or is interrupted.

## How it works

1. Input is read straight into one arena, as much memory as the process can
   get (or `-m`). Text grows up from the bottom and a record for each line
   grows down from the top.
2. When the arena is full its records are sorted with a stable merge sort of
   pointers (insertion sort for slices of 8; input already in order is
   detected and left alone) and written to a temporary file as a run. Input
   that fits in one arena goes straight to the output.
3. The runs are merged up to 12 at a time, each through its own buffer, with
   a small heap choosing the next line. While there are too many runs, the
   cheapest group of adjacent runs is merged into one, just enough for the
   final merge to take the rest at once. Merging only adjacent runs keeps the
   sort stable.

Comparisons use a table for `-f` and compare numbers as digit strings, so
there is no floating point and no limit on their length.

## Building

The same C sources build with C3, CMOC, LLVM and VBCC. Python 3 and the
selected compiler/assembler/linker are required.

```sh
make COMPILER=c3       # default; C3 and LWTOOLS on PATH, C3BASE set
make COMPILER=cmoc     # configure the CMOC source/runtime paths below
make COMPILER=llvm     # configure the OS-9 LLVM environment below
make vbcc             # shared VBCC build configuration
```

For CMOC, set `CMOC_OS9_DIR` to a built `nitros9-c-libs` tree and
`CMOC_SOURCE` to the matching CMOC source checkout. `CMOC_LIB_DIR` can name
the installed library directory; it defaults to `share/cmoc/lib` beside
the compiler's installation prefix. The build creates a private startup
archive with 32 argument slots, using the shared
`build-support/cmoc_runtime.py` helper. The stock eight-slot argument vector
cannot represent the supported combinations of keys, options and files.
The build logs and source/archive hashes are retained in `cmoc-runtime/`.

For LLVM, set `LLVM_CC` to OS-9 mc6809 clang, `LLVM_SYSROOT` to the picolibc
installation, and `LLVM_OS9_COMPAT_ROOT` to `nitros9-c-libs/llvm`.
`LLVM_OS9_COMPAT_LIB` can select a prebuilt archive. The build reserves a
14 KB heap because this runtime's heap-growth hook does not expand it;
this supports the tested 12 KB arena while fitting seven application blocks.
See [VBCC setup](../build-support/vbcc/README.md) for that compiler's
environment and local toolchain fixes.

The command is copied to `sort`. Compiler-specific modules, metadata and
logs are in `build/out/<compiler>/Os/`. `make clean` removes generated output.
The native Microware recipe remains available with `make -f os9.mak`; it
is not exercised by these cross-compiler tests.

## Validation and portability

The [runtime tests](tests/README.md) cover 46 cases per compiler, comparing
stdout and named output files byte for byte, checking native exit statuses,
and checking temporary-file cleanup after successes and errors. Python's
stable byte sorting and Decimal comparisons provide independent oracles.
Datasets force multiple merge stages, full 12-way fan-in, unique/stable keys,
and in-place output. Live PTY tests verify SCF CR/LF output and interrupt a
sort after it has created a temporary run, then check status, cleanup,
unchanged input and stdout terminal settings.

Shared fixes defer opening named output until intermediate merges finish,
so a 12-way merge can use all 16 OS-9 paths. Small arena tails are usable,
and a single temporary run can be copied out without requiring two merge
buffers. Key-number and temporary-path bounds are checked. Flag parsing
keeps loop control outside its switch, and unsigned-byte promotions are
explicit, avoiding CMOC code-generation problems.

Tests use emulation; physical storage and disk-full fault injection are not
covered. The seven-block check covers initial code/data allocation; the
available arena depends on each runtime's heap capacity.

[Recorded validation](build/validation.json) includes module/output hashes,
private CMOC startup provenance and coverage limits.

| Compiler | Module bytes | Initial data bytes |
| --- | ---: | ---: |
| C3 | 17903 | 9141 |
| CMOC | 16846 | 8748 |
| LLVM | 26319 | 23147 |
| VBCC | 19579 | 7116 |
