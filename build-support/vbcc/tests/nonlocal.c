#include <setjmp.h>
#include <stdio.h>
static jmp_buf saved;
static volatile int reached;
static void unwind(void)
{
    volatile char overwrite[64];
    int i;
    for (i = 0; i < sizeof(overwrite); ++i) overwrite[i] = (char)i;
    reached = 1;
    longjmp(saved, 0);
}
int main(void)
{
    int value = setjmp(saved);
    if (value == 0) unwind();
    if (value != 1 || !reached) {
        puts("NONLOCAL JUMP FAIL");
        return 1;
    }
    puts("NONLOCAL JUMP PASS");
    return 0;
}
