/* Portable CoWin command encoding; all four compilers use the same bytes. */
#include "port.h"
#include <os.h>

static char buffer[512];
static unsigned used;
static int output;

static int flushwin()
{
    registers_6809 r;
    int status;
    if (!used) return 0;
    memset(&r, 0, sizeof(r));
    r.a = output;
    r.x = (unsigned)buffer;
    r.y = used;
    status = _os_syscall(0x8a, &r);
    if (status) exit(status);
    used = 0;
    return 0;
}

static int emit_byte(v)
int v;
{
    if (used == sizeof(buffer)) flushwin();
    buffer[used++] = v;
    return 0;
}

static int emit_word(v)
unsigned v;
{
    emit_byte(v >> 8);
    emit_byte(v);
    return 0;
}

static int command(code)
int code;
{
    emit_byte(27);
    emit_byte(code);
    return 0;
}

int maze_open(path)
int *path;
{
    output = open("/w", 3);
    if (output < 0) return -1;
    *path = output;
    return 0;
}

int maze_close(path)
int path;
{
    flushwin();
    return close(path);
}

static int keys_call(path, code, flags, result)
int path, code, flags;
int *result;
{
    registers_6809 r;
    int status;
    flushwin();
    memset(&r, 0, sizeof(r));
    r.a = path;
    r.b = 0x27;
    r.x = flags;
    status = _os_syscall(code, &r);
    if (!status && result) *result = r.a;
    return status;
}

int maze_keys(path, result)
int path;
int *result;
{
    return keys_call(path, 0x8d, 0, result);
}

int maze_sense(path, flags)
int path, flags;
{
    return keys_call(path, 0x8e, flags, (int *)0);
}

int maze_sleep(ticks)
int *ticks;
{
    registers_6809 r;
    flushwin();
    memset(&r, 0, sizeof(r));
    r.x = *ticks;
    return _os_syscall(0x0a, &r);
}

int gfxmove(p, x, y)
int p, x, y;
{
    command(0x40); emit_word(x); emit_word(y); return 0;
}
int gfxline(p, x, y)
int p, x, y;
{
    command(0x44); emit_word(x); emit_word(y); return 0;
}
int gfxrbar(p, x, y)
int p, x, y;
{
    command(0x4b); emit_word(x); emit_word(y); return 0;
}
int gfxcirc(p, radius)
int p, radius;
{
    command(0x50); emit_word(radius); return 0;
}
int gfxfill(p)
int p;
{
    return command(0x4f);
}
int gfxcolor(p, color)
int p, color;
{
    command(0x32); emit_byte(color); return 0;
}
int gfxset(p, type, x, y, width, height, fg, bg, border)
int p, type, x, y, width, height, fg, bg, border;
{
    command(0x20); emit_byte(type); emit_byte(x); emit_byte(y); emit_byte(width); emit_byte(height);
    emit_byte(fg); emit_byte(bg); emit_byte(border); return 0;
}
int gfxcurso(p)
int p;
{
    emit_byte(5); emit_byte(32); return 0;
}
int gfxscale(p, flag)
int p, flag;
{
    command(0x35); emit_byte(flag); return 0;
}
int gfxpal(p, reg, color)
int p, reg, color;
{
    command(0x31); emit_byte(reg); emit_byte(color); return 0;
}
int gfxshow(p)
int p;
{
    command(0x21); return flushwin();
}
int gfxclear(p)
int p;
{
    return emit_byte(12);
}
