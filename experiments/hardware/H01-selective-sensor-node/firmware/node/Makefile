# H01 node firmware. Examples:
#   make ARM=ARM_A
#   make ARM=ARM_B_LP FS_B=256
#   make ARM=ARM_C C_HIST=2 COMMS=COMMS_EVENT
#   make ARM=ARM_SOD COMMS=COMMS_SOD SOD_DELTA_COUNTS=68
#   make ARM=ARM_FLOOR
ARM      ?= ARM_A
C_HIST   ?= 2
COMMS    ?= COMMS_NONE
FS_B     ?= 256
VARIANT  := $(ARM)_h$(C_HIST)_$(COMMS)_fs$(FS_B)$(if $(DELTA_COUNTS),_d$(DELTA_COUNTS))$(if $(SOD_DELTA_COUNTS),_sod$(SOD_DELTA_COUNTS))$(if $(DK_FLASH_DPD),_dpd$(DK_FLASH_DPD))$(if $(PROTECT_BASELINE),_pb$(PROTECT_BASELINE))$(if $(B_LP_BASELINE_HZ),_bl$(B_LP_BASELINE_HZ))$(if $(LPCOMP_REFSEL),_ref$(LPCOMP_REFSEL))$(if $(LPCOMP_HYST),_hy$(LPCOMP_HYST))$(if $(CLOCK_MARK),_cm$(CLOCK_MARK))
TARGET   := h01_node_$(VARIANT)
BUILD    := build/$(VARIANT)
LDSCRIPT := ../mk/h01_nrf52840_ram64k.ld
SRCS     := main.c hw.c adc.c radio.c arm_a.c arm_b.c arm_b_lpcomp.c arm_c.c arm_sod.c \
            detector.c evfeat.c system_nrf52840.c
CFLAGS   += -DARM=$(ARM) -DC_HIST=$(C_HIST) -DCOMMS=$(COMMS) -DFS_B=$(FS_B)u \
            $(if $(DELTA_COUNTS),-DDELTA_COUNTS=$(DELTA_COUNTS)) \
            $(if $(SOD_DELTA_COUNTS),-DSOD_DELTA_COUNTS=$(SOD_DELTA_COUNTS)) \
            $(if $(DK_FLASH_DPD),-DDK_FLASH_DPD=$(DK_FLASH_DPD)) \
            $(if $(PROTECT_BASELINE),-DPROTECT_BASELINE=$(PROTECT_BASELINE)) \
            $(if $(B_LP_BASELINE_HZ),-DB_LP_BASELINE_HZ=$(B_LP_BASELINE_HZ)u) \
            $(if $(LPCOMP_REFSEL),-DLPCOMP_REFSEL=$(LPCOMP_REFSEL)u) \
            $(if $(LPCOMP_HYST),-DLPCOMP_HYST=$(LPCOMP_HYST)u) \
            $(if $(CLOCK_MARK),-DCLOCK_MARK=$(CLOCK_MARK))
include ../mk/common.mk

# Build every image used by the protocol (one per arm/variant). Tuned values are passed later.
matrix:
	$(MAKE) ARM=ARM_FLOOR
	$(MAKE) ARM=ARM_FLOOR DK_FLASH_DPD=0
	$(MAKE) ARM=ARM_A
	$(MAKE) ARM=ARM_A COMMS=COMMS_EVENT
	for f in 1024 512 256 128; do $(MAKE) ARM=ARM_B_LP FS_B=$$f; $(MAKE) ARM=ARM_B_RING FS_B=$$f; done
	$(MAKE) ARM=ARM_B_LP COMMS=COMMS_EVENT
	$(MAKE) ARM=ARM_B_LP PROTECT_BASELINE=1
	for h in 4 16; do $(MAKE) ARM=ARM_B_LP B_LP_BASELINE_HZ=$$h; done
	$(MAKE) ARM=ARM_B_LPCOMP
	$(MAKE) ARM=ARM_B_LPCOMP LPCOMP_HYST=1
	$(MAKE) ARM=ARM_FLOOR CLOCK_MARK=0
	for h in 0 2 3; do $(MAKE) ARM=ARM_C C_HIST=$$h; done
	$(MAKE) ARM=ARM_C C_HIST=2 COMMS=COMMS_EVENT
	$(MAKE) ARM=ARM_SOD COMMS=COMMS_SOD
	$(MAKE) ARM=ARM_SOD COMMS=COMMS_PERIODIC
.PHONY: matrix
