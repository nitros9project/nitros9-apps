# Formatter and manual-reader tests

Build both commands with `make COMPILER=c3|cmoc|llvm|vbcc` in `mroff`.
The Python harnesses use private copies of a Pico-Thing NitrOS-9 boot disk,
Toolshed's `os9`, the matching S-record firmware and `usim09pt`.

```sh
python3 mroff/tests/runtime.py \
  --boot /path/boot.dsk --firmware /path/firmware.srec \
  --emulator /path/usim09pt --os9 /path/os9 \
  --modules mroff/build/out/COMPILER/Os
```

The 131 cases cover all 106 supplied manual pages and 25 focused formatting
and lookup cases. Input includes mixed CR/LF/CRLF, an unterminated line and
final filled paragraph, macro chaining/redefinition, includes, registers,
bold/underline, escaped leading dots, exact alias matching, keyword search,
combined flags, multiple subjects and formatted output through `more`.
A fixed guest clock makes output comparison reproducible. The console must
contain no formatter diagnostics. Output sizes and SHA-256 hashes are recorded
in `runtime/results.json`, beside the modules; every output file is retained.

For real pager prompts and raw terminal checks, first build the launcher
using the shared VBCC toolchain environment:

```sh
python3 mroff/tests/build_helpers.py
python3 mroff/tests/terminal.py \
  --boot /path/boot.dsk --firmware /path/firmware.srec \
  --emulator /path/usim09pt --os9 /path/os9 \
  --modules mroff/build/out/COMPILER/Os \
  --launcher build-support/vbcc/out/mrexec/mrexec
```

The PTY suite sends Enter, Space and quit at native `more` prompts, reads a
complete plain page and formatted page through a shell pipeline, and checks
raw CR/LF output. It verifies the 26 mutable stdout SCF option bytes after
four launches, including repeated raw-mode toggles. Results and raw serial
output are in `terminal/` beside the modules. The launcher is independent of
the application compiler; no serial hardware or network service is used.
