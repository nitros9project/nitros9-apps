/*
**  man.c
**
**  This is a utility originally developed by Pete Lyall and grossly
**  hacked upon by me (Mark Griffith).
**
**  It assumes a lot, and has everything hardcoded into it, but you can
**  use it, or hack it to develop something better.
*/

#include "../mroff/port.h"

int manmatch();
int manfind();
int manexec();
int manline();

#define TRUE 1
#define FALSE 0


#define CLS     putc('\x0c',stderr);

main(argc,argv)
int argc;
char *argv[];
{
     int status = 0, optind = 1;
     char *optionp, *keyword;
     int result, found, option, 
     helponly = FALSE, 
     manonly = FALSE, 
     nofilter = FALSE,
     clibonly = FALSE,
     ndxfound = FALSE;
     char pname[128], cmd[256], ndxbuff[80], *ndxptr;
     
     FILE *ndxfile;

     while (optind < argc) {
          optionp = argv[optind];
          if (optionp[0] != '-' || !optionp[1]) break;
          ++optind;
          if (strcmp(optionp, "--") == 0) break;
          for (++optionp; *optionp; ++optionp) {
          switch(tolower(*optionp))
          {
          case 'm':
               manonly = TRUE;
               helponly = FALSE;
               clibonly = FALSE;
               break;

          case 'h':
               helponly = TRUE;
               manonly = FALSE;
               clibonly = FALSE;
               break;

          case 'f':
               nofilter = TRUE;
               break;

          case 'c':
               clibonly = TRUE;
               manonly = FALSE;
               helponly = FALSE;
               break;

          case 'k':
               if (optionp[1]) keyword = optionp + 1;
               else if (optind < argc) keyword = argv[optind++];
               else usage();
               helpman(keyword);
               return 0;

          case '?':
          default :
               usage();
          }
          }
     }

     if(optind == argc)
          usage();

     for(; optind < argc; optind++)
     {
          found = FALSE;
          if (strlen(argv[optind]) > sizeof(pname) - 32) {
               fprintf(stderr, "man: subject too long\r");
               status = 187;
               goto nextsubject;
          }

          strcat(strcpy(pname,"/dd/defs/"),argv[optind]);

         /* search the DEFS directory */

          if(access(pname,0) == 0)
          {
               found = TRUE;
               sprintf(cmd, "%s%s", nofilter ? "list " : "more ", pname);
               CLS
               result = manexec(cmd);
               if (result) status = result;
               goto nextsubject;
          }

          if(!(manonly || clibonly))

          /* search the help directory */

          {
               strcat(strcpy(pname,"/dd/text/help/"),argv[optind]);
               if(access(pname,0) == 0)
               {
                    found = TRUE;
                    sprintf(cmd, "%s%s", nofilter ? "list " : "more ", pname);
                    CLS
                    result = manexec(cmd);
                    if (result) status = result;
                    goto nextsubject;
               }
          }

          if(!(helponly || clibonly))
          {

          /*
          ** search the docs directory
          **
          ** first look for straight text files with a .docs extension
          */

               strcat(strcat(strcpy(pname,"/dd/text/docs/"),argv[optind]), ".docs");
               if(access(pname,0) == 0)
               {
                    found = TRUE;
                    sprintf(cmd, "%s%s", nofilter ? "list " : "more ", pname);
                    CLS
                    result = manexec(cmd);
                    if (result) status = result;
                    goto nextsubject;
               }

          /*
          ** look for TEXTFORMTTER files with a .tdoc extension
          */

               strcat(strcat(strcpy(pname,"/dd/text/docs/"),argv[optind]), ".tdoc");
               if(access(pname,0) == 0)
               {
                    found = TRUE;
                    sprintf(cmd, "tsfmt %s%s", pname, nofilter ? "" : "! more");
                    CLS
                    result = manexec(cmd);
                    if (result) status = result;
                    goto nextsubject;
               }

          /*
          ** look for mroff formatted files with a .mdoc extension
          */

               strcat(strcat(strcpy(pname,"/dd/text/docs/"),argv[optind]), ".mdoc");
               if(access(pname,0) == 0)
               {
                    found = TRUE;
                    sprintf(cmd, "mroff %s%s", pname, nofilter ? "" : "! more");
                    CLS
                    result = manexec(cmd);
                    if (result) status = result;
                    goto nextsubject;
               }

          /*
          ** look for preformatted manual files with a .man extension
          */

               strcat(strcat(strcpy(pname,"/dd/text/man/"),argv[optind]), ".man");
               if(access(pname,0) == 0)
               {
                    found = TRUE;
                    sprintf(cmd, "%s%s", nofilter ? "list " : "more ", pname);
                    CLS
                    result = manexec(cmd);
                    if (result) status = result;
                    goto nextsubject;
               }

          /*
          ** look for mroff formatted manual files with a .mman extension
          */

               strcat(strcat(strcpy(pname,"/dd/text/man/"),argv[optind]), ".mman");
               if(access(pname,0) == 0)
               {
                    found = TRUE;
                    sprintf(cmd, "mroff %s%s", pname, nofilter ? "" : "! more");
                    CLS
                    result = manexec(cmd);
                    if (result) status = result;
                    goto nextsubject;
               }
          }
          if(!(manonly || helponly))
          {

          /*
          ** look for clib mroff files with a .man extension
          */

               strcat(strcat(strcpy(pname,"/dd/text/clib/man/"),argv[optind]), ".man");
               if(access(pname,0) == 0)
               {
                    found = TRUE;
                    sprintf(cmd, "%s%s", nofilter ? "list " : "more ", pname);

                    chdir("/dd/text/clib/man");     /* to find header file */

                    CLS
                    result = manexec(cmd);
                    if (result) status = result;
                    goto nextsubject;
               }

              /* couldn't find it - check the man page index */

             ndxfound = FALSE;

             if((ndxfile = fopen("/dd/text/clib/man/man.index", MR_READ_MODE)) != NULL)
             {
                 while(manline(ndxbuff,80,ndxfile))
                 {
                     if(manmatch(argv[optind], ndxbuff))
                     {
                         ndxptr = index(ndxbuff, ' ');
                         if (!ndxptr) continue;
                         while (*ndxptr == ' ') ++ndxptr;
                         ndxptr[strcspn(ndxptr, "\r\n")] = 0;
                         ndxfound = TRUE;
                         break;
                     }
                 }
                 fclose(ndxfile);
     
                 if(ndxfound)
                 {
                     strcat(strcpy(pname,"/dd/text/clib/man/"),ndxptr);
                     if(access(pname,0) == 0)
                     {
                         found = TRUE;
                         sprintf(cmd, "%s%s", nofilter ? "list " : "more ", pname);

                         CLS
                         result = manexec(cmd);
                         if (result) status = result;
                         goto nextsubject;
                     }
                }
           }
       }

       if(!found)
           printf("\rSorry - couldn't find any information on '%s'\r", argv[optind]);
nextsubject: ;
    }
    return status;
}

usage()
{
     fprintf(stderr,"\rUsage: man -mhfk [keyword]  subject1 ... subjectN\r");
     fprintf(stderr,"\r       -m  manual pages (for programs) only \r");
     fprintf(stderr,"       -h  help files only\r");
     fprintf(stderr,"       -c  C library manual pages only\r");
     fprintf(stderr,"       -k  search for keyword 's'\r");
     fprintf(stderr,"       -f  no output filtering [e.g. 'more']\r");
     exit(0);
}
/*
** helpman - Search and Print clib help file for strings
*/

helpman(s)
char *s;
{
     char line[256];
     FILE *fp;

     printf("\rSearching for %s....\r\r", s);

     if ((fp = fopen("/dd/text/clib/man/man.help", MR_READ_MODE)) == NULL)
        exit(errno);

     while (manline(line, 256, fp)) {
        if ((manfind(line, s)))
           printf("%s\r", line);
     }
     fclose(fp);
}

/* Match a complete, case-insensitive index key, never a prefix. */
manmatch(name, line)
char *name, *line;
{
     while (*name && *line && tolower(*name) == tolower(*line)) {
          ++name; ++line;
     }
     return *name == 0 && *line == ' ';
}

manfind(line, word)
char *line, *word;
{
     char *p, *q;
     do {
          p = line; q = word;
          while (*q && *p && tolower(*p) == tolower(*q)) { ++p; ++q; }
          if (!*q) return 1;
     } while (*line++);
     return 0;
}

/* Run through the shell so pipelines work with every library's fork API. */
manexec(command)
char *command;
{
     char params[260];
     int pid, child, status;
     strcpy(params, command);
     strcat(params, "\r");
     fflush(stdout);
     fflush(stderr);
     pid = os9fork("shell", strlen(params), params, 1, 1, 0);
     if (pid < 0) return 1;
     do { child = wait(&status); } while (child >= 0 && child != pid);
     return child < 0 ? 1 : status;
}

/* Library fgets implementations disagree on the OS-9 line delimiter. */
manline(line, size, fp)
char *line;
int size;
FILE *fp;
{
     int c, next, used = 0;
     while ((c = fgetc(fp)) != EOF && c != 13 && c != 10)
          if (used < size - 1) line[used++] = c;
     if (c == 13) {
          next = fgetc(fp);
          if (next != 10 && next != EOF) ungetc(next, fp);
     }
     line[used] = 0;
     return c != EOF || used != 0;
}
