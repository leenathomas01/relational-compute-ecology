# H01 shared build rules (GNU make, arm-none-eabi-gcc). Set NRFX_DIR and CMSIS_DIR, e.g.
#   git clone --depth 1 https://github.com/NordicSemiconductor/nrfx.git
#   git clone --depth 1 https://github.com/ARM-software/CMSIS_5.git   (only CMSIS/Core/Include is used)
NRFX_DIR  ?= $(HOME)/ext/nrfx
CMSIS_DIR ?= $(HOME)/ext/cmsis
MDK       := $(NRFX_DIR)/bsp/stable/mdk
CROSS     ?= arm-none-eabi-
CC        := $(CROSS)gcc
OBJCOPY   := $(CROSS)objcopy
SIZE      := $(CROSS)size
COMMON    := ../common

ARCH   := -mcpu=cortex-m4 -mthumb -mfloat-abi=hard -mfpu=fpv4-sp-d16
CFLAGS += $(ARCH) -std=c11 -Os -g3 -Wall -Wextra -Werror -ffunction-sections -fdata-sections \
          -fno-common -DNRF52840_XXAA -D__STACK_SIZE=4096 -D__HEAP_SIZE=0 \
          -Isrc -I$(COMMON) -I$(MDK) -I$(MDK)/nrf52 -I$(CMSIS_DIR)/CMSIS/Core/Include
ASFLAGS := $(ARCH) -DNRF52840_XXAA -D__STACK_SIZE=4096 -D__HEAP_SIZE=0
LDFLAGS += $(ARCH) -Wl,--gc-sections -Wl,-Map=$(BUILD)/$(TARGET).map --specs=nano.specs \
           --specs=nosys.specs -L$(MDK)/common -L$(MDK)/nrf52 -T$(LDSCRIPT)
LDLIBS  := -lm

OBJS := $(patsubst %.c,$(BUILD)/%.o,$(notdir $(SRCS))) $(BUILD)/startup.o
vpath %.c src $(COMMON) $(MDK)/nrf52/nrf52840

all: $(BUILD)/$(TARGET).hex

$(BUILD):
	mkdir -p $@

$(BUILD)/%.o: %.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/startup.o: $(MDK)/nrf52/nrf52840/gcc_startup_nrf52840.S | $(BUILD)
	$(CC) $(ASFLAGS) -c $< -o $@

$(BUILD)/$(TARGET).elf: $(OBJS)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@
	$(SIZE) $@

$(BUILD)/$(TARGET).hex: $(BUILD)/$(TARGET).elf
	$(OBJCOPY) -O ihex $< $@
	sha256sum $@ > $@.sha256

clean:
	rm -rf $(BUILD)

.PHONY: all clean
