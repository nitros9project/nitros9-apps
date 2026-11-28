# Calendar formatting compatibility workaround

The preview library's calendar-formatting path failed during native RMail
queue creation. Instrumentation reached `gmtime` and returned from it, then
failed during the following `asctime` call before returning its string. The
emulator reported an invalid instruction in process data. The exact upstream
cause within this prebuilt-library path is not isolated; this is not a claim
that the application compiler alone caused that failure.

The private `uucpbb_ctime` compatibility wrapper in [bridge.c](../../bridge.c)
now decomposes a nonnegative signed 32-bit Unix timestamp directly and formats
the traditional 26-byte UTC result. It avoids the preview's gmtime/asctime/
strftime path. It checks null/negative input, handles Gregorian leap years,
and uses bounded day/month names. [ctime.c](../../tests/ctime.c) checks the
Unix epoch, one second after it, February 29, 2000, and the signed 32-bit
maximum timestamp. The native CLI suite runs this control as `ctest`.

A separate backend problem appeared while implementing the input check:
with register pressure, `if (!value || *value < 0)` emitted an indexed-operand
X spill whose high-word comparison could branch past its matching pop:

```asm
 pshs x
 ldx 2,s
 ldd 0,x
 subd #0
 blt negative
 bne nonnegative   ; bypasses puls x when the high word is positive
 ldd 2,x
 subd #0
 puls x
```

The wrapper deliberately reads the timestamp into a volatile local before
comparing it. This keeps the comparison operands on the stack, with no
indexed spill across the branch. The timestamp controls exercise high words
of zero and nonzero. A standalone minimized compiler report remains separate
work; no upstream compiler patch for this observation is included here.

UUCPbb's RFC-822 date formatting also strips either CR or LF safely instead
of dereferencing a missing LF delimiter. The full integration tests verify
remote RMail queueing and local delivery after these compatibility changes.
