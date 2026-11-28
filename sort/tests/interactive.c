/* Exercise terminal output and explicitly interrupt a child with active runs. */
#include "cmoc_os9.h"
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv)
{
    struct sgbuf before, after;
    const char *params;
    char go;
    int pid, child, status, aborting;
    aborting=argc>1 && strcmp(argv[1],"abort")==0;
    close(0);
    if(open("/term",3)!=0 || _gs_opt(1,&before)) return 1;
    write(1,"SORTGATE\r",9);
    if(read(0,&go,1)!=1) return 2;
    params=aborting ? "-v -m4k -T /dd/tmp /dd/large\r" : "-m4k /dd/small\r";
    pid=os9fork("sort",strlen(params),(void *)params,1,1,0);
    if(pid<0) return 3;
    if(aborting) {
        while(_gs_rdy(0)<0) tsleep(1);
        if(read(0,&go,1)!=1 || cmoc_kill(pid,3)) return 4;
    }
    do {child=cmoc_wait(&status);} while(child>=0 && child!=pid);
    if(child<0 || status!=(aborting?3:0) || _gs_opt(1,&after) || memcmp(&before,&after,26)) {
        fprintf(stderr,"SORTRESTORE FAIL child=%d status=%d\r",child,status);
        return 5;
    }
    write(1,"SORTRESTORE PASS\r",17);
    return 0;
}
