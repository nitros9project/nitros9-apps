/* Test launcher: keep shell bang syntax out of UUCP addresses, synchronize peers. */
#include "cmoc_os9.h"
#include <os9.h>
#include <string.h>
int main(int argc, char **argv)
{
    char params[256], token;
    struct sgbuf options;
    int i, j, n = 0;
    if (argc < 2) return 1;
    for (i = 2; i < argc; ++i) {
        int length = strlen(argv[i]);
        if (n + length + 2 >= sizeof(params)) return 1;
        for (j = 0; j < length; ++j)
            params[n++] = argv[i][j] == ':' ? '!' : argv[i][j];
        params[n++] = ' ';
    }
    params[n++] = '\r';
    if (strcmp(argv[1], "uucico") == 0) {
        close(0);
        if (open("/term", 3) != 0) return 2;
        if (_gs_opt(0, &options)) return 3;
        options.sg_pause = options.sg_echo = 0;
        if (_ss_opt(0, &options)) return 4;
        if (write(1, "UGATE\r", 6) != 6 || read(0, &token, 1) != 1) return 5;
    }
    return cmoc_os_chain(argv[1], n, params, 1, 1, 0);
}
