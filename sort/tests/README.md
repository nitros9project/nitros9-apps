# sort runtime tests

Build the command with any supported compiler. Build the independent test
helpers using the shared VBCC toolchain environment:

```sh
python3 sort/tests/build_helpers.py
python3 sort/tests/runtime.py \
  --boot /path/boot.dsk --firmware /path/firmware.srec \
  --emulator /path/usim09pt --os9 /path/os9 \
  --module sort/build/out/COMPILER/Os/sort \
  --launcher build-support/vbcc/out/sortexec/sortexec
```

`cases.py` generates 46 deterministic cases. Python's stable byte sort and
Decimal numeric comparison provide independent expected output. Cases cover
reverse/fold/numeric/unique modes, fields and character ranges, multiple keys,
missing fields, binary bytes, multiple files, unterminated final lines,
empty/named/in-place output, arena boundaries, invalid arguments, and input,
output and temporary-directory errors.

Large datasets force several merge stages and a full 12-way fan-in, both to
stdout and to a named input/output file. Status, stdout, saved bytes and
cleanup are checked after every case. Verbose diagnostics must confirm that
the intended merge path ran. The launcher records child status in a file so
expected errors do not abort the enclosing OS-9 procedure; it does not hold
an extra descriptor across the fork. Results, raw output/diagnostics and the
scratch disk remain in `runtime/` beside the module.

For terminal output and interruption:

```sh
python3 sort/tests/terminal.py \
  --boot /path/boot.dsk --firmware /path/firmware.srec \
  --emulator /path/usim09pt --os9 /path/os9 \
  --module sort/build/out/COMPILER/Os/sort \
  --launcher build-support/vbcc/out/sortwatch/sortwatch
```

The PTY suite checks sorted CR/LF terminal output, then requests native OS-9
signal 3 after a completed temporary run. The launcher polls SS.Ready rather
than blocking a terminal read while its child writes progress. The test
requires exit status 3, removal of every temporary file, unchanged input,
and unchanged mutable stdout SCF options after both launches. Results and
raw serial data remain in `terminal/` beside the module.

Each harness uses a private copy of the supplied Pico-Thing boot disk.
No physical terminal or network service is required.
