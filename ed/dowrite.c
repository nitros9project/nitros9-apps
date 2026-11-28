/*      dowrite.c       */
#include <stdio.h>
#include "tools.h"
#include "ed.h"

extern int diag;

int dowrite(from, to, fname, apflg)
int from, to;
char *fname;
int apflg;
{
  FILE *fp;
  int lin, err;
  int lines;
  long bytes;
  char *str;
  LINE *lptr;

  err = 0;

  lines = bytes = 0;
  if (diag) printf("\"%s\" ", fname);
  if ((fp = fopen(fname, (apflg ? ED_APPEND_MODE : ED_WRITE_MODE))) == NULL) {
        printf("file open error\r");
        return(ERR);
  }
  lptr = getptr(from);
  for (lin = from; lin <= to; lin++) {
        str = lptr->l_buff;
        lines++;
        bytes += strlen(str) + 1;
        if (fputs(str, fp) == EOF) {
                printf("file write error\r");
                err = ERR;
                break;
        }
        if (putc(NL, fp) == EOF) { err = ERR; break; }
        lptr = lptr->l_next;
  }
  if (diag) printf("%d lines %ld bytes\r", lines, bytes);
  if (fclose(fp) != 0) err = ERR;
  return(err);
}

