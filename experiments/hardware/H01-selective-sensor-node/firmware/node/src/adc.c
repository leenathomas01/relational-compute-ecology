/* H01 SAADC modes — see adc.h. Register-level, nRF52840. UNTESTED ON HARDWARE.
 * PPI channels 0-3 are reserved for this module. */
#include "adc.h"
#include "hw.h"
#include "config.h"

enum { MODE_OFF, MODE_STREAM, MODE_LP, MODE_CAPTURE };
static volatile int mode;
static int16_t *s_ring;
static uint32_t s_block, s_nblocks;
static volatile uint32_t s_filling, s_done;
static void (*s_on_block)(uint32_t);
static volatile int16_t lp_result;
static void (*s_on_limit)(void);
static void (*s_on_sample)(int16_t);
static volatile uint8_t lp_candidate;
static volatile uint8_t capture_done;
volatile uint8_t adc_limit_low_flag;

static uint32_t ch_config(int long_tacq)
{
    return (SAADC_CH_CONFIG_RESP_Bypass << SAADC_CH_CONFIG_RESP_Pos) |
           (SAADC_CH_CONFIG_RESN_Bypass << SAADC_CH_CONFIG_RESN_Pos) |
           (SAADC_CH_CONFIG_GAIN_Gain1_2 << SAADC_CH_CONFIG_GAIN_Pos) |
           (SAADC_CH_CONFIG_REFSEL_Internal << SAADC_CH_CONFIG_REFSEL_Pos) |
           ((long_tacq ? SAADC_CH_CONFIG_TACQ_40us : SAADC_CH_CONFIG_TACQ_3us) << SAADC_CH_CONFIG_TACQ_Pos) |
           (SAADC_CH_CONFIG_MODE_SE << SAADC_CH_CONFIG_MODE_Pos) |
           (SAADC_CH_CONFIG_BURST_Disabled << SAADC_CH_CONFIG_BURST_Pos);
}

static void saadc_common(uint32_t psel, int long_tacq)
{
    NRF_SAADC->RESOLUTION = SAADC_RESOLUTION_VAL_12bit;
    NRF_SAADC->OVERSAMPLE = 0;
    NRF_SAADC->SAMPLERATE = 0;                    /* task-triggered */
    NRF_SAADC->CH[0].CONFIG = ch_config(long_tacq);
    NRF_SAADC->CH[0].PSELN = 0;
    NRF_SAADC->CH[0].PSELP = psel;
    NRF_SAADC->INTENCLR = 0xFFFFFFFFu;
    NRF_SAADC->ENABLE = 1;
    NVIC_SetPriority(SAADC_IRQn, 1);
    NVIC_EnableIRQ(SAADC_IRQn);
}

static void saadc_off(void)
{
    for (uint32_t ch = 0; ch < 4; ch++) hw_ppi_disable(ch);
    hw_rtc2_stop();
    NRF_SAADC->INTENCLR = 0xFFFFFFFFu;
    NRF_SAADC->EVENTS_STOPPED = 0;
    NRF_SAADC->TASKS_STOP = 1;
    while (!NRF_SAADC->EVENTS_STOPPED) { }
    NRF_SAADC->EVENTS_STOPPED = 0;
    NRF_SAADC->ENABLE = 0;
    mode = MODE_OFF;
}

void SAADC_IRQHandler(void)
{
    if (mode == MODE_STREAM) {
        /* END is handled before STARTED: if both are pending, the START triggered by END (PPI)
         * has already latched the next block, and STARTED must then point PTR one further. */
        if (NRF_SAADC->EVENTS_END) {
            NRF_SAADC->EVENTS_END = 0;
            uint32_t finished = s_filling;
            s_filling = (s_filling + 1) % s_nblocks;
            s_done++;
            if (s_on_block) s_on_block(finished);
        }
        if (NRF_SAADC->EVENTS_STARTED) {
            NRF_SAADC->EVENTS_STARTED = 0;
            /* PTR is latched at START: point it at the block after the one now filling */
            uint32_t next = (s_filling + 1) % s_nblocks;
            NRF_SAADC->RESULT.PTR = (uint32_t)(s_ring + next * s_block);
        }
    } else if (mode == MODE_LP) {
        if (NRF_SAADC->EVENTS_CH[0].LIMITH) {
            NRF_SAADC->EVENTS_CH[0].LIMITH = 0;
            if (s_on_limit) s_on_limit();
        }
        if (NRF_SAADC->EVENTS_CH[0].LIMITL) {
            NRF_SAADC->EVENTS_CH[0].LIMITL = 0;
            adc_limit_low_flag = 1;
            if (s_on_limit) s_on_limit();
        }
        if (NRF_SAADC->EVENTS_END) {
            NRF_SAADC->EVENTS_END = 0;
            if (lp_candidate && s_on_sample) s_on_sample(lp_result);
        }
    } else if (mode == MODE_CAPTURE) {
        if (NRF_SAADC->EVENTS_END) {
            NRF_SAADC->EVENTS_END = 0;
            capture_done = 1;
        }
    }
}

void adc_stream_start(uint32_t fs, int16_t *ring, uint32_t block, uint32_t nblocks,
                      void (*on_block)(uint32_t))
{
    saadc_common(AIN_S, 0);
    s_ring = ring; s_block = block; s_nblocks = nblocks; s_filling = 0; s_done = 0;
    s_on_block = on_block;
    NRF_SAADC->RESULT.PTR = (uint32_t)ring;
    NRF_SAADC->RESULT.MAXCNT = block;
    mode = MODE_STREAM;
    NRF_SAADC->EVENTS_STARTED = NRF_SAADC->EVENTS_END = 0;
    NRF_SAADC->INTENSET = SAADC_INTENSET_STARTED_Msk | SAADC_INTENSET_END_Msk;
    hw_ppi(0, &NRF_RTC2->EVENTS_TICK, &NRF_SAADC->TASKS_SAMPLE);
    hw_ppi(1, &NRF_SAADC->EVENTS_END, &NRF_SAADC->TASKS_START);
    NRF_SAADC->TASKS_START = 1;
    hw_rtc2_tick(fs);
}

void adc_stream_stop(void) { saadc_off(); }
uint32_t adc_stream_blocks_done(void) { return s_done; }

void adc_lp_set_limits(int16_t lo, int16_t hi)
{
    NRF_SAADC->CH[0].LIMIT = ((uint32_t)(uint16_t)hi << SAADC_CH_LIMIT_HIGH_Pos) |
                             ((uint32_t)(uint16_t)lo << SAADC_CH_LIMIT_LOW_Pos);
}

void adc_lp_limit_irq(int on_high, int on_low)
{
    NRF_SAADC->EVENTS_CH[0].LIMITH = 0;
    NRF_SAADC->EVENTS_CH[0].LIMITL = 0;
    if (on_high) NRF_SAADC->INTENSET = SAADC_INTENSET_CH0LIMITH_Msk;
    else NRF_SAADC->INTENCLR = SAADC_INTENCLR_CH0LIMITH_Msk;
    if (on_low) NRF_SAADC->INTENSET = SAADC_INTENSET_CH0LIMITL_Msk;
    else NRF_SAADC->INTENCLR = SAADC_INTENCLR_CH0LIMITL_Msk;
}

void adc_lp_start(uint32_t fs, int16_t lo, int16_t hi, void (*on_limit)(void),
                  void (*on_sample)(int16_t))
{
    saadc_common(AIN_S, 0);
    s_on_limit = on_limit;
    s_on_sample = on_sample;
    lp_candidate = 0;
    NRF_SAADC->RESULT.PTR = (uint32_t)&lp_result;
    NRF_SAADC->RESULT.MAXCNT = 1;
    adc_lp_set_limits(lo, hi);
    mode = MODE_LP;
    adc_lp_limit_irq(1, 0);
    hw_ppi(0, &NRF_RTC2->EVENTS_TICK, &NRF_SAADC->TASKS_START);
    hw_ppi(1, &NRF_SAADC->EVENTS_STARTED, &NRF_SAADC->TASKS_SAMPLE);
    hw_ppi(2, &NRF_SAADC->EVENTS_END, &NRF_SAADC->TASKS_STOP);
    hw_rtc2_tick(fs);
}

void adc_lp_candidate(int on)
{
    lp_candidate = (uint8_t)(on != 0);
    NRF_SAADC->EVENTS_END = 0;
    if (on) {
        NRF_SAADC->INTENSET = SAADC_INTENSET_END_Msk;
        mk_set(PIN_MK_ADC);
    } else {
        NRF_SAADC->INTENCLR = SAADC_INTENCLR_END_Msk;
        mk_clr(PIN_MK_ADC);
    }
}

int16_t adc_lp_last(void) { return lp_result; }
void adc_lp_stop(void) { saadc_off(); }

void adc_capture(uint32_t fs, int16_t *buf, uint32_t n)
{
    mk_set(PIN_MK_ADC);
    saadc_common(AIN_S, 0);
    NRF_SAADC->RESULT.PTR = (uint32_t)buf;
    NRF_SAADC->RESULT.MAXCNT = n;
    mode = MODE_CAPTURE;
    capture_done = 0;
    NRF_SAADC->EVENTS_STARTED = NRF_SAADC->EVENTS_END = 0;
    NRF_SAADC->INTENSET = SAADC_INTENSET_END_Msk;
    NRF_SAADC->TASKS_START = 1;
    while (!NRF_SAADC->EVENTS_STARTED) { }
    hw_ppi(0, &NRF_RTC2->EVENTS_TICK, &NRF_SAADC->TASKS_SAMPLE);
    hw_rtc2_tick(fs);
    while (!capture_done) hw_sleep();
    saadc_off();
    mk_clr(PIN_MK_ADC);
}

int16_t adc_single(uint32_t psel, int long_tacq)
{
    static volatile int16_t r;
    saadc_common(psel, long_tacq);
    NRF_SAADC->INTENCLR = 0xFFFFFFFFu;
    NRF_SAADC->RESULT.PTR = (uint32_t)&r;
    NRF_SAADC->RESULT.MAXCNT = 1;
    NRF_SAADC->EVENTS_STARTED = NRF_SAADC->EVENTS_END = 0;
    NRF_SAADC->TASKS_START = 1;
    while (!NRF_SAADC->EVENTS_STARTED) { }
    NRF_SAADC->TASKS_SAMPLE = 1;
    while (!NRF_SAADC->EVENTS_END) { }
    NRF_SAADC->EVENTS_END = 0;
    saadc_off();
    return r;
}
