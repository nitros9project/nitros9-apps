# OS-9 preview setjmp/longjmp loses the return address

The 6809 Release 1 Preview 2026-01-25 OS-9 library saves S, Y and U in
`setjmp`, but leaves the return PC in its original stack slot. Later calls
reuse that slot. `longjmp` restores S and executes RTS, so it can return to
a different address. Kermit's serial signal handler exposed this as a jump
into data and an invalid instruction. This is a runtime-library defect.

The replacement in [native.s](../../native.s) copies the return PC into the
fourth word of the existing eight-byte `jmp_buf`. It restores S past the
original return slot, restores Y/U and jumps through the saved PC. A zero
jump value is converted to one, as required by C. The bridge checks the
buffer size at compile time.

[nonlocal.c](../../tests/nonlocal.c) reuses the stack after setjmp and checks
that longjmp(buf, 0) returns one. Build with `tests/build_regressions.py`
and execute through `tests/runtime.py` on an isolated NitrOS-9 disk.
The replacement also passes Kermit's bidirectional binary/text transfers
and timeout/retry tests. This is a local proposed fix, not an upstream release.
