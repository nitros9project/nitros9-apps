/* Library/ABI differences; editor code is shared by all compilers. */
#ifndef ED_PORT_H
#define ED_PORT_H
#include <stdio.h>
/* cmoc_signal uses native OS-9 numbers, independent of libc SIGINT. */
#define ED_SIGINT 3
#if defined(ED_CMOC) || defined(ED_LLVM) || defined(APPS_VBCC)
#include <stdlib.h>
#include <string.h>
#endif
#ifdef ED_LLVM
#include "cmoc_os9.h"
#define signal cmoc_signal
#endif
#if defined(ED_LLVM) || defined(APPS_VBCC)
#define ED_READ_MODE "rb"
#define ED_WRITE_MODE "wb"
#define ED_APPEND_MODE "ab"
#else
#define ED_READ_MODE "r"
#define ED_WRITE_MODE "w"
#define ED_APPEND_MODE "a"
#endif
#endif
