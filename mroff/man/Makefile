COMPILER ?= c3
OPT ?= Os
ifneq ($(filter vbcc,$(MAKECMDGOALS)),)
COMPILER := vbcc
endif
.PHONY: all vbcc clean
all:
	$(MAKE) -C .. COMPILER=$(COMPILER) OPT=$(OPT) all
vbcc: all
clean:
	$(MAKE) -C .. clean
