#include <stdio.h>
static const unsigned char bytes[] = {3, 7, 11, 19};
static const int words[] = {101, 202, 303, 404};
static const char * const pointers[] = {"alpha", "beta"};
static int writable[] = {1, 2};
extern const int public_words[];
extern const int *public_address(void);
static int check(unsigned char i, int offset)
{
    const int *base = words + 1;
    return bytes[i] == 19 && base[offset] == 101 &&
           pointers[1][0] == 'b' && public_words[i] == 44 &&
           public_address()[2] == 33 && writable[1] == 9;
}
int main(void)
{
    writable[1] = 9;
    if (!check(3, -1)) { puts("READONLY FAIL"); return 1; }
    puts("READONLY PASS");
    return 0;
}
