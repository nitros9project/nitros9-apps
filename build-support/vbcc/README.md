# VBCC builds for NitrOS-9 C applications

`make vbcc` at the repository root builds all 40 C commands with the 6809
VBCC preview, vasm and vlink. Outputs are in each package's
`build/out/vbcc/Os/`; source preparation, logs and intermediates are in
`build-support/vbcc/out/`. Legacy C corrections are generally applied to disposable copies. MicroEMACS
uses shared corrected sources for all four compilers. Assembly-only packages are
built by their existing make targets.

## Toolchain setup

Use the **6809 Release 1 Preview 2026-01-25**, vbcc V0.9i pre / hc12 backend
V1.0. The outer preview archive SHA-256 is
`18db043d4d4c8b0a16d4fa4b813616f277fcfb3667be0eda2334a8b8b024917e`;
its compiler `vbcc.tar.gz` SHA-256 is
`e1e80894c972bc38a1fe2804fe4bce8559e4be6e53e4c878de6f459a6929637e`.
Install the preview's native host tools and `targets/6809-os9` runtime.
Toolchain sources retain their upstream licenses and are not vendored here.

Three compiler fixes, a constant-placement option, runtime fixes and a vlink fix are required by this
build configuration. The helpers build private copies; they do not change
the installed toolchain. With the preview and vlink 0.18a sources extracted:

```sh
export VBCC_ROOT=/path/to/installed/vbcc
python3 build-support/vbcc/prepare_compiler.py --source /path/to/vbcc-sources
python3 build-support/vbcc/prepare_vlink.py --source /path/to/vlink-sources
python3 build-support/vbcc/prepare_runtime.py \
  --root "$VBCC_ROOT" --source /path/to/preview/libsrc/6809-os9/rw.s
export VBCC_CC="$PWD/build-support/vbcc/out/compiler/bin/vbcchc12"
export VBCC_VLINK="$PWD/build-support/vbcc/out/vlink/vlink"
export VBCC_RW_OBJECT="$PWD/build-support/vbcc/out/io/rw.o"
export VBCC_OS9_COMPAT_ROOT=/path/to/nitros9-c-libs/llvm
make vbcc
```

Compiler/linker helper output directories must not already exist. Use
`--out` to choose another directory. `VBCC_OS9_COMPAT_ROOT` supplies portable
OS-9 C wrappers and headers; its sibling `lib/getopt.c` is also required.
The assembly bridge in this directory implements the VBCC calling convention
for those wrappers. It does not use LLVM's assembly bridge.

The frontend patch preserves one-past-array offsets. The backend patches fix
an index register overwritten during pointer subtraction, and accumulator
restoration around argument pushes; see the
[pointer report](issues/pointer-subtraction/README.md) and
[row-mapping report](issues/accumulator-restore/README.md). The EOF wrapper
returns zero bytes for OS-9 E$EOF. The vlink patch allows 16-bit PC-relative
wraparound only for the OS-9/6809 output target, needed by larger UUCPbb
commands. These are local proposed fixes, not claims of upstream acceptance.

The OS-9 runtime bridge also replaces `setjmp`/`longjmp` to preserve the
return PC in the existing eight-byte jump buffer and normalize a zero jump
value to one. See the [runtime report](issues/nonlocal-jump/README.md).

## Selecting commands

```sh
python3 build-support/vbcc.py --target sort
python3 build-support/vbcc.py --package kreider
make -C sled vbcc
make -C uucpbb commands COMPILER=vbcc
```

Kermit, SLED, UUCPbb and ViewGIF's existing `build/build.py --compiler vbcc` entry
points also delegate to the shared builder. VBCC currently uses `-O=1023`;
other optimization selectors do not change that setting. `--ticks` sets
Kermit's clock rate (default 60 Hz). Legacy package Makefiles also install
the command at their historical output paths. The root target builds C
commands only; disk packaging remains package-specific. UUCPbb's native
`uumon` assembly component is retained for disk packaging.

Every linked command is checked for its exact OS-9 module name, header parity,
module size and CRC,
and initial code/data block allocation is limited to seven application
blocks. Level 2 reserves MMU slot 7 for the kernel. This does not prove sufficient heap space for every workload.
Build metadata includes compiler/linker hashes and starts with
`runtime_tested: false`; successful linking alone is not runtime validation.

## Runtime validation

`tests/runtime.py` copies a Pico-Thing NitrOS-9 boot disk, installs the built
commands and runs CLI/editor fixtures with `usim09pt`. Pass `--boot`,
`--firmware`, `--emulator`, `--os9` (ToolShed) and `--modules` (the common
output directory). Results and the scratch disk remain under `out/tests/`.
Run `python3 build-support/vbcc/tests/build_regressions.py` before the CLI
suite to build its PC-relative wrap module and safe compiler controls. The
regression sources are `tests/wrap.c`, `wrap.s` and the pointer issue folder.
The intentionally faulty compiler controls must run on separate scratch
boots: their stores through address zero can corrupt the running process.

MicroEMACS has compiler-independent [CLI, ANSI PTY and visible CoCo
interactive suites](../../uemacs/tests/README.md). Its fixes live in the
shared sources; the VBCC preparer no longer applies package-specific fixes.

SLED's `tests/interactive.py` and ViewGIF's `tests/runtime.py` and
`tests/graphics.py` accept the VBCC module paths directly. The local UUCPbb
and serial suites below extend this coverage. External providers, login
authentication and physical modem operation remain unverified.

`tests/uucp_workflows.py` accepts the same five native-test paths and tests
startup/help, empty/count/read mailbox behavior, news persistence at the
50-group limit and rejection of unknown peers. It creates isolated fixtures
with no configured remote systems. `kermit/tests/serial.py` accepts those
boot/firmware/emulator/os9 paths plus `--module`, `--peer`, and `--helpers`.
Use the VBCC Kermit module, a C3 Kermit peer, and the common VBCC output directory.
It cross-connects two emulator consoles and compares binary/text payloads in
both directions, exercises asymmetric eighth-bit quoting and checksum type 2,
and checks retry exhaustion plus terminal restoration. No physical serial
hardware is involved.

The [UUCP serial suite](../../uucpbb/tests/README.md) additionally queues file
copies in both directions and remote mail between two VBCC guests. It checks
exact binary contents, mailbox delivery and spool cleanup. Its retry case
requires rejection and retransmission after a deliberately damaged packet.
This uses a one-packet serial window and does not establish provider/login,
physical modem or Usenet delivery support.

The private calendar wrapper formats nonnegative 32-bit Unix timestamps
without the preview's failing calendar-formatting path; see the
[compatibility report](issues/calendar-formatting/README.md) for the observed
failure, the indexed-long comparison workaround and regression coverage.

## Module sizes

Sizes below are module bytes, including the OS-9 header and CRC, with the
local fixes and `-O=1023`. They exclude separately allocated process data.

| Command | Bytes |
| --- | ---: |
| adduser | 18690 |
| cb | 10048 |
| chown | 11079 |
| cnvrtmail | 27992 |
| dgrep | 12996 |
| dotilde | 18134 |
| ed | 20027 |
| expire | 21309 |
| fileserv | 29418 |
| fixtext | 8730 |
| kermit | 28691 |
| lb | 10487 |
| login | 19313 |
| mailx | 45809 |
| man | 11916 |
| maze | 8602 |
| mroff | 19227 |
| postnews | 30294 |
| ppc | 8497 |
| readnews | 36671 |
| rmail | 31853 |
| rnews | 30355 |
| sled | 25152 |
| sort | 19579 |
| subscribe | 18219 |
| umacs | 23582 |
| umacsc | 22799 |
| uniq | 9486 |
| unsubscribe | 18240 |
| uucico | 47668 |
| uuclean | 26380 |
| uucp | 21476 |
| uudecode | 8573 |
| uuencode | 7748 |
| uulog | 16501 |
| uuname | 8192 |
| uuxqt | 22148 |
| viewgif | 24342 |
| viewvef | 5553 |
| whoami | 9196 |

The private `-rodata-pcrel` option places initialized private scalar/array
constants in module code for uucico, mailx and readnews. Public constants,
pointer tables, structures and explicitly attributed objects remain in data,
preserving relocation and cross-object ABI behavior. This removes duplicated
constant storage without reducing mailbox or newsgroup capacities. These three
commands now fit seven application blocks; heap growth still depends on the
remaining space in their allocated data blocks.

| Command | Previous data bytes | Current data bytes | Application blocks |
| --- | ---: | ---: | ---: |
| uucico | 47668 | 5878 | 7 |
| mailx | 45809 | 6104 | 7 |
| readnews | 36671 | 12371 | 7 |

The module-name section is explicitly protected from section garbage collection. ViewGIF uses the existing decimal parser and opens GIF input in binary mode to avoid text translation.

## Recorded validation

The final build passed 80 native CLI/compiler/linker checks, four GIF decoder
fixtures, exact 320 × 192 VEF comparisons in static and flicker modes, live
flicker alternation and ViewVEF playback, and SLED editing/save/reopen tests.
The color bars shift at rows 64 and 128. Ten local UUCPbb workflows and five
VBCC/C3 serial cases pass. Two UUCP integration cases also pass: bidirectional
binary copies and mail delivery, with clean spools, both normally and after
a rejected/retransmitted packet. All 24 UUCPbb commands build with C3, CMOC
and LLVM. SLED also builds with C3, CMOC and LLVM after the prompt-flush fix. See [validation.json](validation.json)
for module sizes, hashes and the limits of this coverage.

MicroEMACS passes 18 command fixtures and ANSI/CoCo interactive workflows
under C3, CMOC, LLVM and VBCC. The tests check saved bytes, mixed line endings,
an unterminated final line, prompts and terminal restoration.

SLED flushes stdout and stderr before each raw keyboard read, so replacement
and save prompts are fully visible while waiting for an answer.

`mroff` and `man` use shared corrected sources across C3, CMOC, LLVM and
VBCC. Each compiler passes 131 formatter/lookup cases, including all 106
KLibc pages with byte-identical output. Live PTY tests exercise native
`more` paging, formatted pipelines, raw CR/LF and repeated mode toggles. See
[recorded results](../../mroff/build/validation.json).

`ed` also builds from shared sources with all four compilers. Each passes
52 exact-output/file cases and an interactive PTY workflow with two SIGINT
recoveries. The former VBCC-only patches are in the shared editor sources.
See [recorded ed validation](../../ed/build/validation.json).

`sort` builds from shared sources across all four compilers. Each passes
46 output/status/cleanup cases and a PTY workflow covering SCF line output
and interruption with active temporary runs. Full 12-way fan-in and named
in-place output are checked. See [sort validation](../../sort/build/validation.json).

`maze` is a shared C CoCo 3 graphics app; see its [build and MAME test instructions](../../maze/README.md).
