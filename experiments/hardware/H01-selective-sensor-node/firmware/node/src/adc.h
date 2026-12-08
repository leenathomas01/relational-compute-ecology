/* H01 SAADC modes. Single channel (CH[0]) only, to stay clear of errata 241/276 (static
 * 400-450 uA after disabling a multi-channel/burst SAADC). UNTESTED ON HARDWARE. */
#ifndef H01_ADC_H
#define H01_ADC_H
#include <stdint.h>

/* Stream: RTC2 TICK -> SAMPLE, END -> START (PPI), consecutive blocks of `block` samples written
 * zero-copy into ring[0 .. block*nblocks). on_block(i) runs in the SAADC IRQ with i = index of
 * the block just completed. */
void adc_stream_start(uint32_t fs, int16_t *ring, uint32_t block, uint32_t nblocks,
                      void (*on_block)(uint32_t));
void adc_stream_stop(void);
uint32_t adc_stream_blocks_done(void);

/* Low-power single-sample mode: RTC2 TICK -> START, STARTED -> SAMPLE, END -> STOP (PPI),
 * MAXCNT 1, CH0 limits armed; on_limit() runs on a LIMITH event; while candidate mode is on,
 * on_sample(x) runs for every sample. */
void adc_lp_start(uint32_t fs, int16_t lim_lo, int16_t lim_hi, void (*on_limit)(void),
                  void (*on_sample)(int16_t));
void adc_lp_set_limits(int16_t lo, int16_t hi);
void adc_lp_candidate(int on);
int16_t adc_lp_last(void);
void adc_lp_stop(void);
void adc_lp_limit_irq(int on_high, int on_low);   /* SOD uses both limit events */
extern volatile uint8_t adc_limit_low_flag;

/* Capture n samples at fs into buf; returns after completion (CPU sleeps meanwhile). */
void adc_capture(uint32_t fs, int16_t *buf, uint32_t n);

/* One blocking conversion of analog input `psel` with long acquisition (40 us) for high-
 * impedance trace nodes. */
int16_t adc_single(uint32_t psel, int long_tacq);

#endif
