/* Check the imported generator/solver independently of CoWin rendering. */
#include <assert.h>
#define main maze_app_main
#include "../maze.c"
#undef main

int gfxmove(int p,int x,int y) {return 0;}
int gfxline(int p,int x,int y) {return 0;}
int gfxrbar(int p,int x,int y) {return 0;}
int gfxcirc(int p,int r) {return 0;}
int gfxfill(int p) {return 0;}
int gfxcolor(int p,int c) {return 0;}
int gfxset(int p,int t,int x,int y,int w,int h,int f,int b,int r) {return 0;}
int gfxcurso(int p) {return 0;}
int gfxscale(int p,int f) {return 0;}
int gfxpal(int p,int r,int c) {return 0;}
int gfxshow(int p) {return 0;}
int gfxclear(int p) {return 0;}
int maze_open(int *p) {return -1;}
int maze_close(int p) {return 0;}
int maze_sense(int p,int f) {return 0;}
int maze_keys(int p,int *k) {return -1;}
int maze_sleep(int *t) {return 0;}

int main(void)
{
    int seed,x,y,d,n,head,tail,edges,nx,ny;
    int qx[MOVE_LIST_SIZE],qy[MOVE_LIST_SIZE];
    int seen[X_MAZE_SIZE][Y_MAZE_SIZE];
    const int dx[4]={0,1,0,-1},dy[4]={-1,0,1,0};
    for(seed=0;seed<100;seed++) {
        srand(seed);
        xoffset_count=seed%XWOBBLE;
        yoffset_count=seed%YWOBBLE;
        initialize_maze();create_maze();
        memset(seen,0,sizeof(seen));
        head=0;tail=1;edges=0;qx[0]=0;qy[0]=0;seen[0][0]=1;
        while(head<tail) {
            x=qx[head];y=qy[head++];
            for(d=0;d<4;d++) {
                nx=x+dx[d];ny=y+dy[d];
                if(nx<0||ny<0||nx>=X_MAZE_SIZE||ny>=Y_MAZE_SIZE)continue;
                assert(!!(maze[x][y]&(WALL_TOP>>d)) ==
                       !!(maze[nx][ny]&(WALL_TOP>>((d+2)%4))));
                if(maze[x][y]&(WALL_TOP>>d))continue;
                edges++;
                if(!seen[nx][ny]) {seen[nx][ny]=1;qx[tail]=nx;qy[tail++]=ny;}
            }
        }
        assert(tail==MOVE_LIST_SIZE);
        assert(edges==2*(MOVE_LIST_SIZE-1));
        solve_maze();
        for(n=0;n<MOVE_LIST_SIZE;n++) {
            x=path[n].cell_x;y=path[n].cell_y;
            assert(x>=0&&x<X_MAZE_SIZE&&y>=0&&y<Y_MAZE_SIZE);
            if(maze[x][y]&START_SQUARE)break;
            d=path[n].dir;assert(d>=0&&d<4);
            assert(!(maze[x][y]&(WALL_TOP>>d)));
            assert(path[n+1].cell_x==x+dx[d]&&path[n+1].cell_y==y+dy[d]);
        }
        assert(n<MOVE_LIST_SIZE);
    }
    puts("100 connected, acyclic mazes with valid solver paths PASS");
    return 0;
}
