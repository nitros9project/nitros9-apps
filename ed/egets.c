/* Read a file line into the editor's bounded, CR-terminated representation. */
#include <stdio.h>
#include "tools.h"
#include "ed.h"

int eightbit = 1;
int nonascii, nullchar, truncated;
int egets(str, size, stream)
char *str;
int size;
FILE *stream;
{
  int c, next, used = 0, overflow = 0;
  while ((c = getc(stream)) != EOF && c != CR && c != LF) {
        if (c > 127) {
                if (!eightbit) c &= 127;
                nonascii++;
        }
        if (c == 0) { nullchar++; continue; }
        if (used < size - 2) str[used++] = c;
        else overflow = 1;
  }
  if (c == EOF && ferror(stream)) return ERR;
  if (c == EOF && used == 0 && !overflow) return 0;
  if (c == CR) {
        next = getc(stream);
        if (next != LF && next != EOF) ungetc(next, stream);
  }
  if (overflow) {
        printf("truncating line\r");
        truncated++;
  }
  if (c == EOF) printf("[Incomplete last line]\r");
  str[used++] = NL;
  str[used] = EOS;
  return used;
}
