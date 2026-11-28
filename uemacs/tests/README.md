# MicroEMACS runtime tests

Build `umacs` and `umacsc` with the selected compiler before testing. Each
harness works with any compiler's modules and uses a private copy of the
provided boot disk. Python 3, Toolshed's `os9` command, and a configured
emulator are required. No network service is contacted.

- `cli.py --boot DISK --firmware SREC --emulator usim09pt --os9 os9 --modules ../build/out/COMPILER/Os`
  runs the 18 shared command fixtures from `build-support/vbcc/tests/cli-cases.json`.
- `terminal.py --boot DISK --firmware SREC --emulator usim09pt --os9 os9 --launcher ueexec --module ../build/out/COMPILER/Os/umacs`
  drives the ANSI editor through a PTY, answers cursor reports, checks screen
  contents and saved bytes, and checks terminal restoration after three launches.
- `interactive.py --boot DISK --roms ROMDIR --mame mame --os9 os9 --state-helper kstate --module ../build/out/COMPILER/Os/umacsc [--watch]`
  exercises the CoCo editor in a visible MAME window and captures screenshots.
  `--watch` throttles playback. The script allows startup and disk writes to
  finish before typing or quitting, including the slower unnamed-buffer launch.

ANSI and CoCo workflows cover insertion, deletion, search followed by text
replacement, kill/yank, save/reopen, discarding changes, saving an unnamed
buffer, blank/long/tabbed lines, mixed line endings and an unterminated final
line. Expected files are compared byte for byte, including OS-9 CR endings.

`launch.c` builds the ANSI launcher; `build_helpers.py` builds it with the
shared VBCC toolchain. The CoCo `kstate` helper is built by the shared VBCC
regression helpers. Configure these as described in the VBCC build README.
Terminal restoration compares the 26 mutable SCF option bytes, through
PD.XOFF. PD.ERR and spare bytes are excluded because they are not settings.

Results, module hashes, emulator logs, scratch disks, and screen captures
are written beside the tested modules in `cli/`, `interactive-ansi/`, and
`interactive-coco/`. A missing result or a nonzero exit is not a pass.
