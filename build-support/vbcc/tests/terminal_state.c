#include "cmoc_os9.h"
#include <stdio.h>
int main(int argc, char **argv)
{
    struct sgbuf options;
    FILE *file;
    int failed;
    if (argc != 2 || _gs_opt(2, &options)) return 1;
    file = fopen(argv[1], "wb");
    if (!file) return 2;
    failed = fwrite(&options, 1, sizeof(options), file) != sizeof(options);
    if (fclose(file)) failed = 1;
    return failed;
}
