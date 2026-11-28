/*
**  I/O routines
**   primatives for roff, higher level than C
*/

#include "nro.h"
static int rawactive;

/*
**      retrieve one line of input text
*/
getlin(p, ifp)
char  *p;
FILE *ifp;
   {
   int   c;
   register char  *q = p;

   while ((c = ngetc(ifp)) != EOF && c != 13 && c != 10) {
      if (q - p >= MAXLINE - 1)
         error("mroff: input line too long", 0, -1);
      *q++ = c;
   }
   *q = EOS;
   if (c == 13) {
      c = ngetc(ifp);
      if (c != 10 && c != EOF) putbak(c);
      c = 13;
   }
#ifdef DEBUG
   if (debug > 2)
      fprintf(stderr, "getline found: <%s>\n", p);
#endif
   if (index(p, eschr))
      expesc(p, temp);
   return (c != EOF || q != p);
   }


/*
**      get character from input file or push back buffer
*/
ngetc(ifp)
FILE *ifp;
   {
   int   c;

   if (pbcount > 0)
      c = (pbb[--pbcount] & 255);
   else
      c = getc(ifp);
   return (c);
   }

/*page*/
/*
** routine to stack an fp and open a new file
**  flevel points to next slot in stack
*/
pushfp(name)
char  *name;
   {
   if (flevel == NFILES)
      error("mroff: .so files nested too deep", name, 0);
   else
      {
      if ((fpstack[flevel++] = fopen(name, MR_READ_MODE)) == NULL)
         {
         error("mroff: pushfp can't open", name, 0);
         --flevel;
         return (ERR);
         }
      else
         return (OK);
      }
   }


/*
**  routine to unstack an fp
**   leaves pointer pointing to empty slot
*/
popfp()
   {
   if (flevel == 0)
      error("mroff: .so stack empty", 0, 0);
   else
      fclose(fpstack[--flevel]);
   }
/*page*/
/*
** push a string back onto the input
*/
pbstr(p)
char  p[];
   {
   int   i;

   for (i = strlen(p) - 1; i >= 0; --i)
      putbak(p[i]);
   }


/*
**      Push character back into input stream
*/
putbak(c)
char  c;
   {
   if (pbcount >= MAXLINE)
      error("mroff: push back buffer overflow", 0, -1);
   pbb[pbcount++] = c;
   }


/*
**      output a null terminated string
*/
putlin(p)
char  *p;
   {
   while (*p != EOS)
      prchar(*p++);
   }


/*
** putchar with test for printing
*/
prchar(c)
int c;
   {
   char output;
   if (prflg) {
      output = c == '\n' ? 13 : c & 0x7f;
      write(1, &output, 1);
   }
   }

/*page*/
/*
** f i x p a t h
**  initialize a new descriptor
**   delete any lines not necessary to copy to new
*/


fixpath(pn)
int   pn;
   {
   register char  *f, *t;
   int   n;

   if (mrgetopt(pn, &oldstat) != 0 || oldstat.sg_class != 0)
      return 0;                  /* get port parms */

   f = (char *)&oldstat;                  /* copy the port options */
   t = (char *)&newstat;
   for (n = sizeof(newstat); n > 0; --n)
      *t++ = *f++;
   newstat.sg_backsp = 0;                     /* 0 = BSE, 1 = BSE-SP-BSE */
   newstat.sg_alf = 0;                       /* 0 = no auto line feed */
   return 1;
   }


setraw()
   {
   if (rawactive) return 0;
   rawactive = fixpath(1) && mrsetopt(1, &newstat) == 0;
   }


setcooked()
   {
   if (rawactive) mrsetopt(1, &oldstat);
   rawactive = 0;
   }


void trap(sig)
int   sig;
   {
   if (bsflg == 0)
      setcooked();
   exit (sig);
   }
