/* H01 node linker script: nRF52840, all RAM use confined to the first 64 kB (RAM0-RAM7) so that
 * the six 32 kB sections of RAM8 can be powered off in System ON (hw.c, ram_power_init).
 * Derived from nrfx bsp/stable/mdk/nrf52/nrf52840/nrf52840_xxaa.ld. */
SEARCH_DIR(.)
GROUP(-lgcc -lc)

MEMORY
{
  FLASH (rx) : ORIGIN = 0x00000000, LENGTH = 0x100000
  EXTFLASH (rx) : ORIGIN = 0x12000000, LENGTH = 0x8000000
  RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 0x10000
  CODE_RAM (rwx) : ORIGIN = 0x800000, LENGTH = 0x40000
}

INCLUDE "nrf_common.ld"
