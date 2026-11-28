/* OS-9 terminal adapter shared by the native and cross builds. */
#ifndef UEOS9_H
#define UEOS9_H
#ifdef UEMACS_LLVM
#include "cmoc_os9.h"
#else
#include <sgstat.h>
#endif
int uegetopts();
int uesetopts();
#endif
