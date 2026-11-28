/*
 * The routines in this file read and write ASCII files from the disk. All of
 * the knowledge about files are here. A better message writing scheme should
 * be used.
 */
#include        <stdio.h>
#include        "ueed.h"

/* C3 and CMOC stdio already use raw OS-9 bytes and accept r/w modes.
 * LLVM and VBCC need binary mode to preserve CR, LF and CRLF distinctly. */
#if defined(OS9) && (defined(UEMACS_LLVM) || defined(APPS_VBCC))
#define UE_READ_MODE "rb"
#define UE_WRITE_MODE "wb"
#else
#define UE_READ_MODE "r"
#define UE_WRITE_MODE "w"
#endif

FILE    *ffp;                           /* File pointer, all functions. */

/*
 * Open a file for reading.
 */
ffropen(fn)
char    *fn;
{
        if ((ffp=fopen(fn, UE_READ_MODE)) == NULL)
                return (FIOFNF);
        return (FIOSUC);
}

/*
 * Open a file for writing. Return TRUE if all is well, and FALSE on error
 * (cannot create).
 */
ffwopen(fn)
char    *fn;
{
#ifdef VMS
        register int    fd;

        if ((fd=creat(fn, 0666, "rfm=var", "rat=cr")) < 0
        || (ffp=fdopen(fd, "w")) == NULL) {
#else
        if ((ffp=fopen(fn, UE_WRITE_MODE)) == NULL) {
#endif
                mlwrite("Cannot open file for writing");
                return (FIOERR);
        }
        return (FIOSUC);
}

/*
 * Close a file. Should look at the status in all systems.
 */
ffclose()
{
        if (fclose(ffp) != FALSE) {
                mlwrite("Error closing file");
                return(FIOERR);
        }
        return(FIOSUC);
}

/*
 * Write a line to the already opened file. The "buf" points to the buffer,
 * and the "nbuf" is its length, less the free newline. Return the status.
 * Check only at the newline.
 */
ffputline(buf, nbuf)
char    buf[];
{
        register int    i;
        for (i = 0; i < nbuf; ++i)
                putc(buf[i]&0xFF, ffp);

#ifdef OS9
        putc(13, ffp);
#else
        putc('\n', ffp);
#endif

        if (ferror(ffp)) {
                mlwrite("Write I/O error");
                return (FIOERR);
        }

        return (FIOSUC);
}

/*
 * Read a line from a file, and store the bytes in the supplied buffer. The
 * "nbuf" is the length of the buffer. Complain about long lines and I/O
 * errors. A final line without a newline is retained. Check for I/O
 * errors too. Return status.
 */
ffgetline(buf, nbuf)
register char   buf[];
{
        register int    c;
        register int    i;

        i = 0;

        while ((c = fgetc(ffp)) != EOF && c != 13 && c != 10) {
                if (i >= nbuf-1) {
                        mlwrite("File has long line");
                        return (FIOERR);
                }
                buf[i++] = c;
        }

        if (c == EOF) {
                if (ferror(ffp)) {
                        mlwrite("File read error");
                        return (FIOERR);
                }

                if (i != 0) {
                        buf[i] = 0;
                        return (FIOSUC);
                }
                return (FIOEOF);
        }

        if (c == 13) {
                int next = fgetc(ffp);
                if (next != 10 && next != EOF) ungetc(next, ffp);
        }
        buf[i] = 0;
        return (FIOSUC);
}


