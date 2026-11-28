/* Library and OS-9 ABI differences; formatter/lookup sources are shared. */
#ifndef MROFF_PORT_H
#define MROFF_PORT_H
#include <stdio.h>
#include <ctype.h>
#if defined(MROFF_LLVM) || defined(APPS_VBCC)
#define MR_READ_MODE "rb"
#else
#define MR_READ_MODE "r"
#endif
#if defined(MROFF_CMOC) || defined(MROFF_LLVM) || defined(APPS_VBCC)
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#define index strchr
#define rindex strrchr
#endif
#ifdef MROFF_LLVM
#include "cmoc_os9.h"
#define getime(p) cmoc_os_getime((cmoc_os_time *)(p))
#define wait cmoc_wait
#define access cmoc_access
#define mrgetopt(p,o) _gs_opt(p,o)
#define mrsetopt(p,o) _ss_opt(p,o)
#else
#include <os9.h>
#include <sgstat.h>
#include <strings.h>
#ifdef MROFF_CMOC
#include <os.h>
#define getime(p) _os_getime((_os_time *)(p))
#define mrgetopt(p,o) getstat(SS_OPT,p,o,0)
#define mrsetopt(p,o) setstat(SS_OPT,p,o,0,0)
#else
#define mrgetopt(p,o) getstat(SS_OPT,p,o)
#define mrsetopt(p,o) setstat(SS_OPT,p,o)
#endif
#endif
#endif
