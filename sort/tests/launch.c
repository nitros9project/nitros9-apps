/* Run one case and record its status without aborting the test procedure. */
#include "cmoc_os9.h"
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv)
{
    char params[512], errors[128];
    int i, n=0, pid, child, status;
    FILE *record;
    if(argc<3) return 1;
    for(i=3;i<argc;++i) {
        int len=strlen(argv[i]);
        if(n+len+2>=sizeof(params)) return 1;
        memcpy(params+n,argv[i],len);n+=len;params[n++]=' ';
    }
    params[n++]='\r';
    fflush(stdout);fflush(stderr);
    strcpy(errors,argv[1]);strcat(errors,".err");
    close(2);
    if(creat(errors,3)!=2) return 1;
    pid=os9fork(argv[2],n,params,1,1,0);
    if(pid<0) status=255;
    else {
        do {child=cmoc_wait(&status);} while(child>=0 && child!=pid);
        if(child<0) status=254;
    }
    record=fopen(argv[1],"w");
    if(!record) return 1;
    fprintf(record,"%d\r",status);
    return fclose(record)!=0;
}
