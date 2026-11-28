# ed runtime validation

Build `ed` using any supported compiler, then run the scripted cases on a
private copy of a Pico-Thing NitrOS-9 boot disk:

```sh
python3 ed/tests/runtime.py \
  --boot /path/boot.dsk --firmware /path/firmware.srec \
  --emulator /path/usim09pt --os9 /path/os9 \
  --modules ed/build/out/COMPILER/Os
```

`cases.json` contains 52 cases, including the original eight shared VBCC
fixtures. Expected stdout and saved files are compared byte for byte, using
OS-9 CR endings. Cases cover editing operations, searches and substitutions,
character-class reuse, captures, malformed patterns, settings, addresses,
write errors, dirty-buffer preservation after a failed append, mixed line
endings, 254-byte limits, truncation, eight-bit/NUL handling, and a 200-line
global-edit workload. Logs, outputs, scratch disk, hashes and `results.json`
remain in `cli/` beside the module. A stalled run or missing output fails.

For the interactive workflow, build the independent launcher using the shared
VBCC toolchain environment:

```sh
python3 ed/tests/build_helpers.py
python3 ed/tests/terminal.py \
  --boot /path/boot.dsk --firmware /path/firmware.srec \
  --emulator /path/usim09pt --os9 /path/os9 \
  --module ed/build/out/COMPILER/Os/ed \
  --launcher build-support/vbcc/out/edexec/edexec
```

The PTY test opens a real guest terminal and checks append/print, an invalid
address, save/reopen, dirty quit and forced quit. It waits for the editor to
process a command before sending the terminal's configured interrupt key,
then verifies two SIGINT/longjmp recoveries without losing the buffer.
The launcher checks child exit status and the 26 mutable stdout SCF option
bytes after all three launches. The saved file is compared exactly. Results
and raw serial output are written to `terminal/` beside the module.

The launcher compiler is independent of the editor compiler. No network
service or physical CoCo is required.
