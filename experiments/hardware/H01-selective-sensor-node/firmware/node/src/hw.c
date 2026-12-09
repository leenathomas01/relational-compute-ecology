/* H01 node hardware helpers. Register-level, nRF52840. UNTESTED ON HARDWARE. */
#include "hw.h"
#include "config.h"
#include "node.h"

static volatile uint32_t rtc1_overflows;
volatile uint8_t hw_timeout_flag;

void RTC1_IRQHandler(void)
{
    if (NRF_RTC1->EVENTS_OVRFLW) {
        NRF_RTC1->EVENTS_OVRFLW = 0;
        rtc1_overflows++;
    }
#if CLOCK_MARK
    if (NRF_RTC1->EVENTS_COMPARE[2]) {
        NRF_RTC1->EVENTS_COMPARE[2] = 0;
        /* the edge itself was produced by PPI at the compare instant; only re-arm here */
        NRF_RTC1->CC[2] = (NRF_RTC1->CC[2] + CLOCK_MARK_PERIOD_TICKS) & 0xFFFFFFu;
    }
#endif
    if (NRF_RTC1->EVENTS_COMPARE[1]) {
        NRF_RTC1->EVENTS_COMPARE[1] = 0;
        NRF_RTC1->INTENCLR = RTC_INTENCLR_COMPARE1_Msk;
        hw_timeout_flag = 1;
    }
}

uint32_t hw_now_ticks(void)
{
    uint32_t ov, c;
    do {
        ov = rtc1_overflows;
        c = NRF_RTC1->COUNTER;
    } while (ov != rtc1_overflows);
    return (ov << 24) | c;
}

void hw_timeout_set(uint32_t ticks)
{
    hw_timeout_flag = 0;
    NRF_RTC1->EVENTS_COMPARE[1] = 0;
    NRF_RTC1->CC[1] = (NRF_RTC1->COUNTER + ticks) & 0xFFFFFFu;
    NRF_RTC1->INTENSET = RTC_INTENSET_COMPARE1_Msk;
}

static void markers_init(void)
{
    const uint32_t outs[] = { PIN_MK_DET, PIN_MK_WAKE, PIN_MK_RADIO, PIN_MK_ADC };
    for (unsigned i = 0; i < sizeof outs / sizeof outs[0]; i++) {
        NRF_P1->PIN_CNF[outs[i]] = (GPIO_PIN_CNF_DIR_Output << GPIO_PIN_CNF_DIR_Pos) |
                                   (GPIO_PIN_CNF_INPUT_Disconnect << GPIO_PIN_CNF_INPUT_Pos);
        NRF_P1->OUTCLR = 1u << outs[i];
    }
    mk_set(PIN_MK_WAKE);
}

void mk_pulse_det(void)
{
    mk_set(PIN_MK_DET);
    for (volatile int i = 0; i < 400; i++) { }   /* ~30 us at 64 MHz; measured in step K4 */
    mk_clr(PIN_MK_DET);
}

static void ram_power_init(void)
{
    /* The linker script places all data and the stack in the first 64 kB (RAM0-RAM7, two 4 kB
     * sections each). Switch off the six 32 kB sections of RAM8 in System ON. Register layout per
     * nrf52840_bitfields.h (POWER.RAM[n].POWERCLR S0POWER..S15POWER); verify in the PS. */
    NRF_POWER->RAM[8].POWERCLR = 0x3Fu << POWER_RAM_POWERCLR_S0POWER_Pos;
}

#ifndef DK_FLASH_DPD
#define DK_FLASH_DPD 1
#endif
#if DK_FLASH_DPD
/* nRF52840 DK external QSPI flash (MX25R6435F) may sit on the measured VDD domain; send the
 * deep-power-down command (0xB9) once at boot by bit-banging SPI mode 0. Pins are the DK's QSPI
 * pins as understood from the DK documentation (CS P0.17, SCK P0.19, IO0 P0.20) — VERIFY against
 * your board revision, and build with DK_FLASH_DPD=0 on any other board. Its effect is measured
 * in step K0 (floor with and without). */
static void dk_flash_deep_power_down(void)
{
    const uint32_t CS = 17, SCK = 19, MOSI = 20;
    NRF_P0->OUTSET = 1u << CS;
    NRF_P0->OUTCLR = (1u << SCK) | (1u << MOSI);
    NRF_P0->PIN_CNF[CS] = GPIO_PIN_CNF_DIR_Output << GPIO_PIN_CNF_DIR_Pos;
    NRF_P0->PIN_CNF[SCK] = GPIO_PIN_CNF_DIR_Output << GPIO_PIN_CNF_DIR_Pos;
    NRF_P0->PIN_CNF[MOSI] = GPIO_PIN_CNF_DIR_Output << GPIO_PIN_CNF_DIR_Pos;
    NRF_P0->OUTCLR = 1u << CS;
    for (int b = 7; b >= 0; b--) {
        if ((0xB9u >> b) & 1u) NRF_P0->OUTSET = 1u << MOSI; else NRF_P0->OUTCLR = 1u << MOSI;
        NRF_P0->OUTSET = 1u << SCK;
        NRF_P0->OUTCLR = 1u << SCK;
    }
    NRF_P0->OUTSET = 1u << CS;
    /* leave CS driven high (deselected); release SCK and MOSI to disconnected inputs */
    NRF_P0->PIN_CNF[SCK] = GPIO_PIN_CNF_INPUT_Disconnect << GPIO_PIN_CNF_INPUT_Pos;
    NRF_P0->PIN_CNF[MOSI] = GPIO_PIN_CNF_INPUT_Disconnect << GPIO_PIN_CNF_INPUT_Pos;
}
#endif

#if CLOCK_MARK
/* Node clock marker: RTC1 COMPARE[2] -> PPI ch 8 -> GPIOTE task toggles PIN_MK_CLOCK every
 * CLOCK_MARK_PERIOD_TICKS. Edge k occurs at RTC1 tick t0 + k * period (hardware-timed, no CPU in
 * the timing path); the power meter records the edges on a logic input, so node timestamps map
 * to meter time (and through the sync pulses to fixture time) without using radio arrivals.
 * Cost: one CPU wake per period to re-arm CC[2]; identical in every arm and reported. */
static void clock_mark_init(void)
{
    NRF_GPIOTE->CONFIG[7] = (GPIOTE_CONFIG_MODE_Task << GPIOTE_CONFIG_MODE_Pos) |
                            (PIN_MK_CLOCK << GPIOTE_CONFIG_PSEL_Pos) | (1u << GPIOTE_CONFIG_PORT_Pos) |
                            (GPIOTE_CONFIG_POLARITY_Toggle << GPIOTE_CONFIG_POLARITY_Pos) |
                            (GPIOTE_CONFIG_OUTINIT_Low << GPIOTE_CONFIG_OUTINIT_Pos);
    uint32_t t0 = (NRF_RTC1->COUNTER + CLOCK_MARK_PERIOD_TICKS) & 0xFFFFFFu;
    NRF_RTC1->CC[2] = t0;
    NRF_RTC1->EVENTS_COMPARE[2] = 0;
    NRF_RTC1->EVTENSET = RTC_EVTENSET_COMPARE2_Msk;
    NRF_RTC1->INTENSET = RTC_INTENSET_COMPARE2_Msk;
    hw_ppi(8, &NRF_RTC1->EVENTS_COMPARE[2], &NRF_GPIOTE->TASKS_OUT[7]);
    h01_runlog.clock_mark_t0_ticks = t0;            /* RTC1 starts at 0 just before: no overflow yet */
    h01_runlog.clock_mark_period_ticks = CLOCK_MARK_PERIOD_TICKS;
}
#endif

void hw_init(void)
{
    NRF_POWER->DCDCEN = 1;                      /* REG1 DC/DC (DK has the inductor; verify) */
    NRF_CLOCK->LFCLKSRC = CLOCK_LFCLKSRC_SRC_Xtal << CLOCK_LFCLKSRC_SRC_Pos;
    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
    NRF_CLOCK->TASKS_LFCLKSTART = 1;
    while (!NRF_CLOCK->EVENTS_LFCLKSTARTED) { }
    NRF_CLOCK->EVENTS_LFCLKSTARTED = 0;
    NRF_RTC1->PRESCALER = 0;
    NRF_RTC1->INTENSET = RTC_INTENSET_OVRFLW_Msk;
    NVIC_SetPriority(RTC1_IRQn, 2);
    NVIC_EnableIRQ(RTC1_IRQn);
    NRF_RTC1->TASKS_START = 1;
    markers_init();
    ram_power_init();
#if DK_FLASH_DPD
    dk_flash_deep_power_down();
#endif
#if CLOCK_MARK
    clock_mark_init();
#endif
    SCB->SCR |= SCB_SCR_SEVONPEND_Msk;
}

void hw_sleep(void)
{
    mk_clr(PIN_MK_WAKE);
    __WFE();
    __SEV();
    __WFE();
    mk_set(PIN_MK_WAKE);
}

void hw_hfclk_start(void)
{
    NRF_CLOCK->EVENTS_HFCLKSTARTED = 0;
    NRF_CLOCK->TASKS_HFCLKSTART = 1;
    while (!NRF_CLOCK->EVENTS_HFCLKSTARTED) { }
}

void hw_hfclk_stop(void) { NRF_CLOCK->TASKS_HFCLKSTOP = 1; }

void hw_ppi(uint32_t ch, volatile uint32_t *evt, volatile uint32_t *task)
{
    NRF_PPI->CH[ch].EEP = (uint32_t)evt;
    NRF_PPI->CH[ch].TEP = (uint32_t)task;
    NRF_PPI->CHENSET = 1u << ch;
}

void hw_ppi_fork(uint32_t ch, volatile uint32_t *task) { NRF_PPI->FORK[ch].TEP = (uint32_t)task; }

void hw_ppi_disable(uint32_t ch) { NRF_PPI->CHENCLR = 1u << ch; }

void hw_rtc2_tick(uint32_t fs)
{
    NRF_RTC2->TASKS_STOP = 1;
    NRF_RTC2->TASKS_CLEAR = 1;
    NRF_RTC2->PRESCALER = (32768u / fs) - 1u;   /* 1024 -> 31, 256 -> 127, 128 -> 255 */
    NRF_RTC2->EVTENSET = RTC_EVTENSET_TICK_Msk;
    NRF_RTC2->TASKS_START = 1;
}

void hw_rtc2_stop(void)
{
    NRF_RTC2->TASKS_STOP = 1;
    NRF_RTC2->EVTENCLR = RTC_EVTENCLR_TICK_Msk;
}
