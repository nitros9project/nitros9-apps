#include <stdio.h>
#include "ueed.h"
#include "ueos9.h"
#ifdef UEMACS_LLVM
#define UE_CALL(code,r) cmoc_os_syscall(code,r)
#else
#include <os9.h>
#ifdef UEMACS_CMOC
#include <os.h>
#define UE_CALL(code,r) _os_syscall(code,r)
#else
#define UE_CALL(code,r) _os9(code,r)
#endif
#endif

/* Keep the ABI-specific register structures inside this adapter. */
static int status(code, selector, options, rows, cols)
int code, selector;
struct sgbuf *options;
int *rows, *cols;
{
#if defined(UEMACS_LLVM) || defined(UEMACS_CMOC)
    registers_6809 r;
    memset(&r, 0, sizeof(r));
    r.a = 0;
    r.b = selector;
    r.x = (unsigned)options;
    if (UE_CALL(code, &r)) return -1;
    if (rows) *rows = r.y;
    if (cols) *cols = r.x;
#else
    struct registers r;
    memset(&r, 0, sizeof(r));
    r.rg_a = 0;
    r.rg_b = selector;
    r.rg_x = (unsigned)options;
    if (UE_CALL(code, &r)) return -1;
    if (rows) *rows = r.rg_y;
    if (cols) *cols = r.rg_x;
#endif
    return 0;
}
int uegetopts(options)
struct sgbuf *options;
{
    return status(0x8d, 0, options, 0, 0);
}
int uesetopts(options)
struct sgbuf *options;
{
    return status(0x8e, 0, options, 0, 0);
}
int ttready()
{
    return status(0x8d, 1, 0, 0, 0) == 0;
}
int ttsize(rows, cols)
int *rows, *cols;
{
    return status(0x8d, 0x26, 0, rows, cols) == 0;
}
