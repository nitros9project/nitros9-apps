# Native UUCP integration checks

`serial.py` copies a Pico-Thing NitrOS-9 boot disk twice and cross-connects
its emulator console PTYs. All systems, accounts, files and spools are local
test fixtures. The original boot disk is unchanged. No external network or
modem connection is made.

Build the applications with the shared VBCC toolchain, then build the test
launcher using the same toolchain environment:

```sh
make vbcc
python3 uucpbb/tests/build_helpers.py
python3 uucpbb/tests/serial.py \
  --boot /path/to/bench.dsk \
  --firmware /path/to/rel_picothing.srec \
  --emulator /path/to/usim09pt \
  --os9 /path/to/toolshed/os9 \
  --modules build-support/vbcc/out
```

Repeat with `--case retry` to corrupt one byte in the first g-protocol data
frame without fixing its checksum. The test requires a receiver rejection,
an observed retransmission, and successful completion afterward.

Both cases queue file copies with `uucp`, transfer 1,042-byte payloads containing
all 256 byte values in both directions (including a master/slave role switch),
queue remote mail with `rmail`, and invoke `uuxqt` to deliver it into the remote
mailbox. They compare both binary files exactly, check the delivered subject
and body, and require both spools to contain no C., D. or X. work files.
The job-file transfer is also checked for Unix LF endings, independently of
the receiving OS-9 text reader. Each result records module and boot hashes.

The suite uses a one-packet receive window. Larger unthrottled PTY bursts
produced checksum retries; SCF buffering and serial timing need further
investigation before larger windows are claimed as validated. Physical
serial timing is not validated. The direct-link chat sends a NUL after the
master port opens; the harness then releases the slave's introduction. This
avoids losing Shere to the master's initial input flush.

`launch.c` is a test helper, not an installed application command. It passes
bang addresses directly to F$Chain (test arguments use `:` in place of `!`
to avoid ShellPlus interpretation) and gates the protocol until both guests
are ready. `procs` and `rename` come from the boot disk. Results, scratch disks,
packet captures, and a readable `live.log` stay under `build/out/serial/`.
Use `tail -F uucpbb/build/out/serial/live.log` to watch the exchange.

This validates UUCPbb peers built with VBCC. It does not validate an Internet
UUCP provider, login/password authentication, real modem dialing, or Usenet
article delivery.
