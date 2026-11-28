# MicroEMACS for OS-9

The Bob Santy/Bob Larson MicroEMACS port, distributed by Jim Omura in 1986.
The original distribution message is preserved below.

## Building

Both terminal variants build from the same C sources with C3, CMOC, LLVM,
or VBCC. Python 3 and the selected compiler/assembler/linker must be installed.

```sh
make COMPILER=c3       # default; set C3BASE, put C3 and LWTOOLS on PATH
make COMPILER=cmoc     # set CMOC_OS9_DIR to a built nitros9-c-libs tree
make COMPILER=llvm     # see the LLVM environment below
make vbcc             # shared VBCC configuration linked below
```

LLVM requires an OS-9 mc6809 compiler, picolibc sysroot, and OS-9 compatibility
library:

```sh
export LLVM_CC=/path/to/llvm/bin/clang
export LLVM_SYSROOT=/path/to/picolibc/stage/usr/local
export LLVM_OS9_COMPAT_ROOT=/path/to/nitros9-c-libs/llvm
# Optional: reuse an already-built compatibility library.
export LLVM_OS9_COMPAT_LIB="$LLVM_OS9_COMPAT_ROOT/out/Os/libcmoc_os9_compat.a"
make COMPILER=llvm
```

See [VBCC setup and local toolchain fixes](../build-support/vbcc/README.md)
for the VBCC configuration. The build produces `umacs` for ANSI terminals
and `umacsc` for CoCo terminal control codes, with compiler-specific modules,
metadata and logs in `build/out/<compiler>/Os/`. `make clean` removes generated
build output and commands. The historical on-target makefile remains
`uemacs.mak`.

## Runtime validation

The [test harnesses](tests/README.md) exercise both terminal variants and
verify saved bytes and terminal settings. The editor accepts CR, LF and CRLF
input, retains a final line without a newline, and saves OS-9 CR line endings.
Both variants query terminal dimensions; ANSI also supports cursor-report
negotiation. All four compilers pass the 18 command fixtures and both
interactive workflows; [recorded validation](build/validation.json) contains
the tested module sizes, hashes and coverage limits.

C3 and CMOC use their libraries' native `r`/`w` modes; LLVM and VBCC use binary
modes to preserve incoming line endings. Syscall ABI differences are isolated
in `ueos9.c`. Editing code is shared, including an explicit flag assignment
that avoids a C3 code-generation error with compound member assignments.

## Original distribution message

```text
From: jimomura@lsuc.UUCP (Jim Omura)
Newsgroups: net.micro.6809
Subject: MicroEMACS OS-9 Part 1 of 7
Message-ID: <1197@lsuc.UUCP>
Date: Sun, 4-May-86 12:51:35 EDT
Article-I.D.: lsuc.1197
Posted: Sun May  4 12:51:35 1986
Date-Received: Sun, 4-May-86 15:07:58 EDT
Reply-To: jimomura@lsuc.UUCP (Jim Omura)
Organization: Barrister & Solicitor, Toronto
Lines: 414
Summary:



     These files are the best I could do to get 'microEMACS' for OS-9
'here'.  This is the now legendary Bob Santy/Bob Larson port which time
and luck have conspired to keep out of the hands of most OS-9'ers.
As it is, it's being brought to you from Usenet, to my Color Computer,
to BIX, to Bob Santy, to Bob Larson, to me, to BIX again, to my
Spectravideo CP/M machine, to 'lsuc', to the net.  That's only part
of the story and doesn't even go into the *days* I wasted just trying
to upload it from my Color Computer to 'lsuc' and other fiascos.

     Please, someone, use it.  That's make me feel much better about
the whole mess.

                                           Cheers! -- Jim Omura
```
