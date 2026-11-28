/* Normalize command input without reading past an interactive carriage return. */
#include "tools.h"
#include "ed.h"

int edline(buf, size)
char *buf;
int size;
{
  static int skip_lf;
  int c, used = 0, overflow = 0;
  for (;;) {
        c = getc(stdin);
        if (skip_lf) {
                skip_lf = 0;
                if (c == LF) continue;
        }
        if (c == EOF) {
                if (used == 0 && !overflow) return 0;
                break;
        }
        if (c == CR || c == LF) {
                skip_lf = c == CR;
                break;
        }
        if (used < size - 2) buf[used++] = c;
        else overflow = 1;
  }
  buf[used++] = NL;
  buf[used] = EOS;
  return overflow ? ERR : used;
}
