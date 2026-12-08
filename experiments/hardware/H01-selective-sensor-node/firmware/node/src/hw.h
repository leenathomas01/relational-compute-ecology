/* H01 node hardware helpers. UNTESTED ON HARDWARE. */
#ifndef H01_HW_H
#define H01_HW_H
#include <stdint.h>
#include "nrf.h"
#include "board.h"

void     hw_init(void);                 /* DC/DC, LFXO, RTC1 timebase, markers, RAM power */
uint32_t hw_now_ticks(void);            /* RTC1 32768 Hz extended to 32 bits */
void     hw_sleep(void);                /* WFE with WAKE marker low while sleeping */
void     hw_hfclk_start(void);          /* HFXO (radio needs it) */
void     hw_hfclk_stop(void);
void     hw_ppi(uint32_t ch, volatile uint32_t *evt, volatile uint32_t *task);
void     hw_ppi_fork(uint32_t ch, volatile uint32_t *task);
void     hw_ppi_disable(uint32_t ch);
void     hw_rtc2_tick(uint32_t fs_hz);  /* start RTC2 TICK at fs (1024/512/256/128 Hz) */
void     hw_rtc2_stop(void);
void     hw_timeout_set(uint32_t ticks_from_now);  /* RTC1 CC[1] one-shot -> hw_timeout_flag */
extern volatile uint8_t hw_timeout_flag;

static inline void mk_set(uint32_t pin) { NRF_P1->OUTSET = 1u << pin; }
static inline void mk_clr(uint32_t pin) { NRF_P1->OUTCLR = 1u << pin; }
void mk_pulse_det(void);

#endif
