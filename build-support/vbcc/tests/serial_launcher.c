/* Give a startup procedure's child a read/write serial stdin. */
#include "cmoc_os9.h"
#include <os9.h>
#include <string.h>
int main(int argc, char **argv)
{
    char params[256];
    struct sgbuf options;
    int i, n = 0;
    for (i = 1; i < argc; ++i) {
        int length = strlen(argv[i]);
        if (n + length + 2 >= sizeof(params)) return 1;
        memcpy(params + n, argv[i], length);
        n += length;
        params[n++] = ' ';
    }
    params[n++] = '\r';
    close(0);
    if (open("/term", 3) != 0) return 2;
    if (_gs_opt(0, &options)) return 3;
    options.sg_pause = 0;
    if (_ss_opt(0, &options)) return 4;
    return cmoc_os_chain("kermit", n, params, 1, 1, 0);
}
