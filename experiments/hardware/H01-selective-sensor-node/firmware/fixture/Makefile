# H01 fixture firmware (stimulus, reference DAQ, sync, receiver). Outside the energy boundary.
#   make                     # uses src/schedule_gen.h (generate it per run with tools/)
TARGET   := h01_fixture
BUILD    := build
LDSCRIPT  = $(MDK)/nrf52/nrf52840/nrf52840_xxaa.ld
SRCS     := main.c stim_synth.c system_nrf52840.c
include ../mk/common.mk
