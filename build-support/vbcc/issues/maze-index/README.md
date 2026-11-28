# Full-width struct-array offset narrowed to B-indexed addressing

Observed with the locally patched VBCC 6809 preview used by this repository
(compiler SHA-256 `5788e480edea2fbfca958f9e46ede36b25c034c3aeca775840e3446704b47f18`).
The issue reproduces independently of CoWin and graphics syscalls.

## Reproduce

```
vbcchc12 -cpu=6809 -pcrel -drel -O=1023 repro.c -o=repro.s
```

The [small reproducer](repro.c) indexes six-byte structures with an unrestricted
16-bit unsigned index. The [observed output](repro.s) calculates `index * 6`
in D, then loads fields with `ldd b,x`:

```
lbsr (__mulint16)
leax 0+moves,u
pshs b,a
ldd b,x
```

B-indexed addressing uses a signed eight-bit offset. It cannot represent the
full product: for example, index 300 decrements to 299, whose byte offset is
1794 (`0x0702`); using B instead accesses offset 2. Even offsets 128–255 are
interpreted as negative.

Expected: use the full D offset, or first add it to a pointer with `leax d,x`
and read fields relative to that pointer.

## Application evidence and workaround

The original maze backtracking expression read the wrong move-list entry,
producing invalid coordinates (a graphics-free backend recorded 4640, 16660).
The graphics driver then rejected its commands with OS-9 error 189. The native
preview write wrapper stored that error at `errno+1`, so the application first
reported error 001 while reading an unchanged zero errno. The errno layout is
an additional wrapper limitation, not the cause of the bad index.

A second occurrence affected the solver's backtracking drawing call: two
`ldx b,x` instructions selected the wrong path-entry coordinates/direction.
A controlled identical-maze benchmark caught this through unequal completed
frame pixels even though the app produced a nonblank animated display.

The shared maze source now computes a `struct maze_step *` once and reads the
fields through it in both backtracking sites. The resulting assembly uses `leax d,x; ldd ,x++` and a
subsequent field load. This avoids the narrowing without compiler-specific
application code. The corrected VBCC module passes CoCo 3 MAME drawing,
animation and SPACE-exit checks. The shared host algorithm checks also pass
100 seeds under address and undefined-behavior sanitizers.

This record has not been sent upstream. It identifies the affected local
compiler build; a pristine upstream build has not been tested here.
