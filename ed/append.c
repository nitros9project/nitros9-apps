/*      append.c        */
#include <stdio.h>
#include "tools.h"
#include "ed.h"

int append(line, glob)
int line, glob;
{
  int stat;
  char lin[MAXLINE];

  if (glob) return(ERR);
  curln = line;
  while (1) {
        if (nflg) printf("%6d. ", curln + 1);

        stat = edline(lin, MAXLINE);
        if (stat == 0) return EOF;
        if (stat < 0) return ERR;
        if (lin[0] == '.' && lin[1] == NL) return (0);
        stat = ins(lin);
        if (stat < 0) return(ERR);
        fchanged = TRUE;

  }
}

