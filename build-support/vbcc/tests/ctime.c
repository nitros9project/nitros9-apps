#include <stdio.h>
#include <string.h>
#include <time.h>
char *uucpbb_ctime(const time_t *);
int main(void)
{
    static const time_t values[] = {0L, 1L, 951782400L, 2147483647L};
    static const char *expected[] = {
        "Thu Jan  1 00:00:00 1970\n", "Thu Jan  1 00:00:01 1970\n",
        "Tue Feb 29 00:00:00 2000\n", "Tue Jan 19 03:14:07 2038\n"
    };
    int i;
    for (i = 0; i < 4; ++i) {
        char *text = uucpbb_ctime(&values[i]);
        if (!text || strcmp(text, expected[i])) {
            puts("CTIME FAIL");
            return 1;
        }
    }
    puts("CTIME PASS");
    return 0;
}
