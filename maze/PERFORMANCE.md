# Maze performance

VBCC and LLVM are effectively tied on this controlled maze. VBCC takes 0.66%
less elapsed time than LLVM; both take about 16% less time than C3/CMOC.
CMOC produces the smallest installed module. These are results for this
application and one controlled layout, not a general compiler ranking.

## Identical-layout comparison

| Compiler | Generate/draw (s) | Solve/draw (s) | Total (s) | Installed bytes |
| --- | ---: | ---: | ---: | ---: |
| C3 | 10.982 | 19.719 | 30.701 | 8,308 |
| CMOC | 10.620 | 19.835 | 30.455 | 7,186 |
| LLVM | 8.785 | 17.110 | 25.895 | 10,596 |
| VBCC | 8.838 | 16.887 | 25.725 | 8,602 |

Three fresh MAME runs per build produced identical timings to the recorded
precision. All four completed-frame pixel buffers have the same SHA-256 hash.
The shared test-only 16-bit generator replaces each library's rand() for this
comparison. Generation, solving, CoWin commands and the 512-byte output buffer
otherwise use the shared application sources.

Timings use MAME's emulated clock, so host throttle/window rendering speed
does not determine the result. Phase-boundary instrumentation flushes queued
graphics before recording a timestamp. Module startup, window/palette setup
and the deliberate three-second sleep are excluded. The benchmark uses
private instrumented binaries; installed binary sizes in the table refer to
the normal builds, whose bytes are unchanged by measurement. Physical hardware
and additional controlled layouts have not been benchmarked.

## Native library layouts

| Compiler | Generate/draw (s) | Solve/draw (s) | Total (s) |
| --- | ---: | ---: | ---: | ---: |
| C3 | 11.284 | 17.402 | 28.687 |
| CMOC | 10.748 | 10.782 | 21.530 |
| LLVM | 10.672 | 11.876 | 22.549 |
| VBCC | 9.029 | 14.610 | 23.639 |

CMOC finishes its native-library layout first, but the layouts and solver
work differ. The C3 and VBCC native completed images happen to match exactly;
the CMOC and LLVM images differ. Use the identical-layout comparison to compare
compiler performance on equal work.

## Correctness found during measurement

The pixel-equality control exposed a second instance of the VBCC eight-bit
indexed-load issue in solver backtracking. The first timing attempt painted
the wrong rejected-path rectangles and was rejected. Both generator and solver
backtracking now use full-width pointers in the shared source. Only the corrected
builds appear above. The [reproducer](../build-support/vbcc/issues/maze-index/README.md)
records the affected compiler and generated instructions.

See [raw timings, module hashes and pixel hashes](build/performance.json) and
[the reproducible benchmark driver](tests/benchmark.py). Test binaries write
phase markers to an unmapped cartridge address and are for MAME only; they
remain in ignored build/out/benchmark rather than being installed.
