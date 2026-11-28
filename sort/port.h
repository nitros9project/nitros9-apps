/* Library and OS-9 ABI differences; sorting code is shared. */
#ifndef SORT_PORT_H
#define SORT_PORT_H
#include <stdio.h>
#if defined(SORT_CMOC) || defined(SORT_LLVM) || defined(APPS_VBCC)
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#endif
#ifdef SORT_LLVM
#include "cmoc_os9.h"
#define open cmoc_open
#define creat cmoc_creat
#define sort_getopt(p,o) _gs_opt(p,o)
#else
#ifdef SORT_CMOC
#include <os.h>
#include <unistd.h>
#include <signal.h>
#define sort_getopt(p,o) getstat(0,p,o,0)
#else
#define sort_getopt(p,o) getstat(0,p,o)
#endif
#endif
#endif
