#ifndef MAZE_PORT_H
#define MAZE_PORT_H
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#ifdef MAZE_LLVM
#define open cmoc_open
#endif
#define _SS_KEYSENSE_SPACE 128
int maze_open();
int maze_close();
int maze_keys();
int maze_sense();
int maze_sleep();
int gfxmove();
int gfxline();
int gfxrbar();
int gfxcirc();
int gfxfill();
int gfxcolor();
int gfxset();
int gfxcurso();
int gfxscale();
int gfxpal();
int gfxshow();
int gfxclear();
#endif
