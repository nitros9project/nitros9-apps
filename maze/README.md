# Maze

Maze generates and solves a 39 × 24 maze in a CoCo 3 graphics window under
NitrOS-9 Level 2. Walls and the successful route are white; rejected routes
are dark gray. It pauses for three seconds and redraws at a slightly shifted
position. Press **SPACE** to close the window and return to the shell.

Run `maze` from an interactive CoWin shell. It opens `/w` as a type-6 window
with a 640 × 200 drawing area. The boot must provide CoWin, grfdrv and a `/w`
descriptor. It does not run on a serial-only terminal or a CoCo 1/2.

The imported version seeds the generator with zero on every iteration. This
port preserves that behavior: each compiler/runtime produces a repeatable
maze, with subsequent drawings shifted on screen. Different C library random
number generators can produce different layouts.

## Build

One application source and one small CoWin protocol adapter build with C3,
CMOC, LLVM-MC6809 and VBCC. No application assembly is required, and no separate
compiler-specific graphics library is linked.

```sh
make                         # C3
make COMPILER=cmoc
make COMPILER=llvm
make vbcc
```

Each command produces `maze` and retains its validated OS-9 module and metadata
under `build/out/<compiler>/Os/`. `make clean` removes generated output.

- C3: put C3 and LWTOOLS on PATH; set `C3BASE` to its headers/runtime installation.
- CMOC: put CMOC and LWTOOLS on PATH; set `CMOC_OS9_DIR` to a built
  [nitros9-c-libs](https://github.com/nitros9project/nitros9-c-libs) checkout.
- LLVM: set `LLVM_CC`, `LLVM_SYSROOT`, `LLVM_OS9_COMPAT_ROOT`, and optionally
  `LLVM_OS9_COMPAT_LIB`, as for the other apps. The sysroot must contain OS-9
  picolibc and the compatibility library must use the matching compiler ABI.
- VBCC: follow the [shared build guide](../build-support/vbcc/README.md),
  including its required local compiler/runtime fixes.

Recorded module sizes (headers, initialized data and CRC included; reserved
RAM is separate):

| Compiler | Module bytes | Initial data bytes |
| --- | ---: | ---: |
| C3 | 8,308 | 23,682 |
| CMOC | 7,186 | 24,821 |
| LLVM | 10,596 | 20,336 |
| VBCC | 8,602 | 20,393 |

CMOC and LLVM retain the imported 5,518-byte stack reservation. C3 and VBCC
use their installed runtime/linker reservations (the C3 host linker shim
ignores the legacy `-m` option). Builds check the module length,
header parity, CRC, name and the seven-block application allocation limit.

## Validation

`tests/graphics.py` copies a prepared CoCo 3 boot disk, installs the selected
module, boots MAME, captures two frames and checks that animation changes the
display. It holds SPACE, then verifies a shell command creates a marker file.
Use `--watch --label C3` to run with a visible emulator window.
[Recorded validation](build/validation.json) identifies the tested module hashes.

```sh
python3 tests/graphics.py --boot /path/to/boot.dsk --roms /path/to/roms \
  --mame /path/to/mame --os9 /path/to/os9 \
  --module build/out/c3/Os/maze --watch --label C3
```

The test requires Pillow and sets MAME's monitor configuration to RGB for consistent
palette interpretation. Different monitor modes can render palette 7 as gray
or dark red. Screenshots and results are retained beside the
module in `graphics/`. The imported MAME scenario and CMOC reference images
are under `tests/mame`; its Lua script uses the original library repository's
`gxtest` harness. The standalone Python runner above does not require that
harness or assume identical layouts across C libraries.

## Performance measurement

[Measured results](PERFORMANCE.md) compare elapsed time on identical layouts.

`tests/benchmark.py` makes private instrumented copies of the four builds.
It uses MAME's emulated clock to time generation/drawing and solving separately,
excluding startup and the three-second pause. It tests both the native library
random layouts and a shared 16-bit generator with identical layouts. Three
fresh emulator runs per case provide repeated measurements; completed-frame
pixel hashes must match across the shared-layout builds.

Build the regular profiles first so their compiler/link logs and the shared
VBCC runtime are available. Supply the same boot/ROM/tool arguments as the
graphics runner (without `--module`); `--repeats` defaults to 3. Set the compiler
environment variables required by the normal builds. Outputs remain under
ignored `build/out/benchmark/`; benchmark binaries are for MAME only and use
an unmapped cartridge I/O address for phase markers. Production binaries
remain unchanged.

## Four-panel comparison video

After running the benchmark, `tests/video.py` records the four same-layout
builds in MAME and creates `build/out/video/maze-four-compilers.mp4`. C3 and
CMOC occupy the top row; LLVM and VBCC occupy the bottom row. Runs start at
the generation marker, play at real emulated speed and freeze on completion.
Labels show normal application module sizes and measured phase times.

Supply the same boot/ROM/tool arguments as the benchmark. The renderer requires
Pillow and FFmpeg (`--ffmpeg`), or the `imageio-ffmpeg` Python package. Use
`--font` to select a font outside macOS. Raw capture files are removed after
successful encoding; `--keep-raw` retains them. The MP4 and QA frames remain
local generated artifacts rather than repository binaries.

## Origin

Moved from `nitros9-c-libs/graphictest/maze.c` at commit
`972a01e` into this repository. The source credits Brian C. White's OS-9/CoCo 3
conversion and Delphi user WOAY's screen-boundary fixes dated November 18,
1993. It describes an earlier HP adaptation of a Sun-provided program. Those
notices are retained; the imported file supplies no separate license text.

The move replaces the graphics-library calls with portable CoWin byte encoding,
uses distinct member/function names for C3, and makes the existing deterministic
seed explicit. The maze generation and depth-first solving algorithms remain
shared across compilers. The imported end-of-generation backtrack now checks
for an empty move list before accessing it; its old order read before the array. Backtracking uses an explicit full-width
pointer to avoid a [VBCC indexed-load issue](../build-support/vbcc/issues/maze-index/README.md).

A host check (`tests/algorithm.c`) generates 100 seeds and checks connected,
acyclic passages and valid solver paths with address/undefined-behavior sanitizers.
Build it with `cc -std=gnu89 -fsanitize=address,undefined tests/algorithm.c -o /tmp/maze-algorithm`.
