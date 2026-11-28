# mroff, man and the Kreider C library manual

Mark Griffith's 1990 package of documentation for Carl Kreider's C library
(KLibc, in `nitros9-languages/ccompiler/klibc`), from the OS-9/6809 archive:
`PROG/Unpacked/SRC/CLib_Krieder_91_doc.lzh`. CR line endings are converted
to LF. Each file was first committed as archived, and every later change is
in a commit of its own. Griffith's [original notes](ARCHIVE-NOTES.md) and `NOTICE` describe the
package as he released it.

None of the files carries a copyright or licence notice.

| Directory | Contents |
|-----------|----------|
| `mroff`   | `mroff`, an nroff-like text formatter adapted from Kernighan and Plauger's *Software Tools*, with its manual, `mroff.mdoc` |
| `man`     | `man`, an on-line manual reader by Pete Lyall, reworked by Griffith |
| `clib`    | mroff sources for 106 KLibc pages, the `header` macros they include, `make.mans`, the print scripts, and `man.index` and `man.help` |

## Building

Both commands build from the same C sources with C3, CMOC, LLVM and VBCC:

```sh
make COMPILER=c3       # default; C3 and LWTOOLS on PATH, C3BASE set
make COMPILER=cmoc     # CMOC_OS9_DIR points to a built nitros9-c-libs tree
make COMPILER=llvm     # LLVM_CC, LLVM_SYSROOT, LLVM_OS9_COMPAT_ROOT set
make vbcc             # shared VBCC toolchain configuration
```

For LLVM, set `LLVM_CC` to the OS-9 mc6809 clang, `LLVM_SYSROOT` to the
picolibc installation, and `LLVM_OS9_COMPAT_ROOT` to `nitros9-c-libs/llvm`.
Set `LLVM_OS9_COMPAT_LIB` to reuse an existing compatibility archive; otherwise
the builder builds it. See [VBCC setup](../build-support/vbcc/README.md) for
the VBCC environment and required toolchain fixes. Python 3 is required.

The commands are copied to `mroff/mroff` and `man/man`. Compiler-specific
modules, metadata and logs are in `build/out/<compiler>/Os/`. `make clean`
removes generated output. The preserved `os9.mak` files in each source
directory support the native Microware C/KLibc build.

## Validation

[Runtime tests](tests/README.md) format all 106 supplied KLibc pages and
exercise macros, includes, number registers, emphasis, mixed line endings,
escaped command characters, and final paragraphs without a newline. Manual
lookup tests cover search priority, aliases, keyword search, grouped options,
multiple subjects, missing pages and native shell pipelines. Live PTY tests
exercise the native `more` pager with Enter, Space and quit, and verify
formatter terminal-option restoration through repeated raw-mode toggles.

Portability fixes live in the shared sources. `mroff/port.h` handles library
and OS-9 ABI differences; the VBCC preparer applies no formatter-specific
rewrites. Input accepts CR, LF and CRLF. Output uses OS-9 CR endings, with
explicit CR/LF in raw printer mode. Lines longer than the input buffer are
rejected. The tests use emulators; physical terminals and printers are not
covered.


The [recorded validation](build/validation.json) includes module and output
hashes. All 131 cases produce identical bytes across the four compilers.

| Compiler | `mroff` bytes | `man` bytes |
| --- | ---: | ---: |
| C3 | 14634 | 7868 |
| CMOC | 15699 | 10121 |
| LLVM | 26495 | 15995 |
| VBCC | 19227 | 11916 |

## Where man looks

`man name` shows the first of:

1. `/dd/defs/name`, a header file;
2. `/dd/text/help/name`, a help file;
3. `/dd/text/docs/name.docs` (plain text) or `name.mdoc` (mroff source);
4. `/dd/text/man/name.man` (formatted) or `name.mman` (mroff source);
5. `/dd/text/clib/man/name.man`, a formatted KLibc page, or the page
   `man.index` names for it (so `man rindex` finds `strings.man`).

`man -k word` lists the KLibc pages whose one-line summary in `man.help`
contains `word`. Pages go through `more`; `-f` uses `list` instead.

## Formatting the KLibc pages

The KLibc pages are shipped as mroff sources and formatted once, on the
target:

    chd /dd/text/clib
    make.mans

which writes each formatted page to `/dd/text/clib/man`. `printdocs`
prints the whole manual on `/p` instead.

## Changes from the archive

- `mroff` includes `sgstat.h`, where it had Griffith's own `scfstat.h`, and
  copies the terminal options as a whole.
- `mroff` and `man` define `TRUE` and `FALSE`.
- `man` looks under `/dd/text` where it had `/h1/misc`, and lists a page found
  through the index, where it formatted it a second time.
- `make.mans` does not format `sleep.txt` and `system.txt`, which are not in
  the archive, and runs mroff from the execution directory where it loaded
  it first, so a failed `load` no longer stops the script.
- `os9.mak` replaces mroff's archived makefile and links with `rlink`
  against KLibc.
