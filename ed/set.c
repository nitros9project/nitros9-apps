/*      set.c   */
#include <stdio.h>
#include "tools.h"
#include "ed.h"

struct tbl {
  char *t_str;
  int t_option;
  int t_val;
} *t, tbl[] = {

  { "number", 0, TRUE },
  { "nonumber", 0, FALSE },
  { "list", 1, TRUE },
  { "nolist", 1, FALSE },
  { "eightbit", 2, TRUE },
  { "noeightbit", 2, FALSE },
  { 0, 0, 0 }
};

int set()
{
  char word[16];
  int i;

  inptr++;
  if (*inptr != 't') {
        if (*inptr != SP && *inptr != HT && *inptr != NL) return(ERR);
  } else
        inptr++;

  if (*inptr == NL) return(show());
  /* Skip white space */
  while (*inptr == SP || *inptr == HT) inptr++;

  for (i = 0; *inptr != SP && *inptr != HT && *inptr != NL;)
        if (i < sizeof(word) - 1) word[i++] = *inptr++;
        else return ERR;
  word[i] = EOS;
  for (t = tbl; t->t_str; t++) {
        if (strcmp(word, t->t_str) == 0) {
                switch (t->t_option) {
                    case 0: nflg = t->t_val; break;
                    case 1: lflg = t->t_val; break;
                    case 2: eightbit = t->t_val; break;
                }
                return(0);
        }
  }
  return(0);
}

int show()
{
  extern int version;

  printf("ed version %d.%d\r", version / 100, version % 100);
  printf("number %s, list %s\r", nflg ? "ON" : "OFF", lflg ? "ON" : "OFF");
  return(0);
}

