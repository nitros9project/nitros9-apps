/*      doread.c        */
#include <stdio.h>
#include "tools.h"
#include "ed.h"

extern int diag;

int doread(lin, fname)
int lin;
char *fname;
{
  FILE *fp;
  int err;
  long bytes;
  int lines;
  static char str[MAXLINE];

  err = 0;
  nonascii = nullchar = truncated = 0;

  if (diag) printf("\"%s\" ", fname);
  if ((fp = fopen(fname, ED_READ_MODE)) == NULL) {
        printf("file open err\r");
        return(ERR);
  }
  curln = lin;
  for (lines = 0, bytes = 0; (err = egets(str, MAXLINE, fp)) > 0;) {
        bytes += strlen(str);
        if (ins(str) < 0) {
                printf("file insert error\r");
                err = ERR;
                break;
        }
        lines++;
  }
  fclose(fp);
  if (err < 0) return(err);
  if (diag) {
        printf("%d lines %ld bytes", lines, bytes);
        if (nonascii) printf(" [%d non-ascii]", nonascii);
        if (nullchar) printf(" [%d nul]", nullchar);
        if (truncated) printf(" [%d lines truncated]", truncated);
        printf("\r");
  }
  return(err);
}

