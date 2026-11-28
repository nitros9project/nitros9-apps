/* Run ed with a real serial stdin and verify restoration afterward. */
#include "cmoc_os9.h"
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv)
{
    struct sgbuf before, after;
    char params[256], go;
    int i, n=0, pid, result, status, options_ok;
    if (argc<2) return 1;
    for(i=2;i<argc;++i) {
        int length=strlen(argv[i]);
        if(n+length+2>=sizeof(params)) return 1;
        memcpy(params+n,argv[i],length);n+=length;params[n++]=' ';
    }
    params[n++]='\r';
    close(0);
    if(open("/term",3)!=0 || _gs_opt(1,&before)) return 2;
    fprintf(stdout,"EDGATE %u\r", ((unsigned char *)&before)[16]);
    fflush(stdout);
    if(read(0,&go,1)!=1) return 3;
    pid=os9fork(argv[1],n,params,1,1,0);
    if(pid<0) return 4;
    do { result=cmoc_wait(&status); } while(result>=0 && result!=pid);
    options_ok = _gs_opt(1,&after) == 0;
    if(result<0 || status || !options_ok || memcmp(&before,&after,26)) {
        fprintf(stderr,"EDRESTORE FAIL pid=%d result=%d status=%d\n",pid,result,status);
        if(options_ok) for(i=0;i<26;++i) if(((unsigned char *)&before)[i]!=((unsigned char *)&after)[i])
            fprintf(stderr,"option %d: %u -> %u\n",i,((unsigned char *)&before)[i],((unsigned char *)&after)[i]);
        return 5;
    }
    write(1,"EDRESTORE PASS\r",15);
    return 0;
}
