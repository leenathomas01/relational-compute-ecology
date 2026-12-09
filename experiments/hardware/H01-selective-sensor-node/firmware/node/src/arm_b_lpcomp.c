/*
 * Arm-B candidate B-LPCOMP (added by the 2026-12-09 audit): the nRF52840's on-chip low-power
 * comparator watches S (second connection on AIN4) against a fixed fraction of VDD; an UP crossing
 * wakes the CPU, which arms a 20 ms timeout; a DOWN crossing before the timeout cancels (strict
 * persistence, the digital counterpart of the C-board with jumper J3 fitted). If S is still above
 * the reference when the timeout expires, the node fires: DET marker, 512-sample capture on AIN0,
 * shared feature code (no pre-trigger history), optional report, refractory, re-arm when below.
 *
 * Purpose: (1) step K5 measures LPCOMP's real System-ON cost with this image running idle (the
 * only prior is a support-forum figure of ~17 uA); (2) the same image is a candidate arm-B
 * configuration whose inclusion is decided by measured complete energy, timing and quality, not
 * by a peripheral-current threshold.
 *
 * Known limits of the design (reported, not hidden): the reference is a fixed VDD fraction
 * (REFSEL Ref3_16Vdd = 0.5625 V at 3.0 V, i.e. ~62 mV above a 0.50 V baseline), so it cannot follow
 * baseline drift and scales with VDD; the on-chip hysteresis option is 50 mV, not 17 mV.
 * An AC-coupled variant (LPCOMP fed from a passive high-pass with its own bias divider) would track
 * drift; it is classified as mixed-signal (research question RQ2) and documented, not built here.
 * UNTESTED ON HARDWARE.
 */
#include "config.h"
#if ARM == ARM_B_LPCOMP
#include "hw.h"
#include "adc.h"
#include "node.h"

static int16_t post[N_POST];
static volatile uint8_t up_flag, down_flag;
static volatile uint32_t up_t;
enum { IDLE, PENDING, REFRACTORY } state;

void COMP_LPCOMP_IRQHandler(void)
{
    if (NRF_LPCOMP->EVENTS_UP) {
        NRF_LPCOMP->EVENTS_UP = 0;
        up_t = hw_now_ticks();
        up_flag = 1;
    }
    if (NRF_LPCOMP->EVENTS_DOWN) {
        NRF_LPCOMP->EVENTS_DOWN = 0;
        down_flag = 1;
    }
    if (NRF_LPCOMP->EVENTS_READY) NRF_LPCOMP->EVENTS_READY = 0;
    if (NRF_LPCOMP->EVENTS_CROSS) NRF_LPCOMP->EVENTS_CROSS = 0;
}

static int above(void)
{
    NRF_LPCOMP->TASKS_SAMPLE = 1;
    return (NRF_LPCOMP->RESULT & 1u) == LPCOMP_RESULT_RESULT_Above;
}

void arm_init(void)
{
    NRF_LPCOMP->PSEL = LPCOMP_PSEL << LPCOMP_PSEL_PSEL_Pos;
    NRF_LPCOMP->REFSEL = LPCOMP_REFSEL << LPCOMP_REFSEL_REFSEL_Pos;
    NRF_LPCOMP->HYST = LPCOMP_HYST ? LPCOMP_HYST_HYST_Enabled : LPCOMP_HYST_HYST_Disabled;
    NRF_LPCOMP->ANADETECT = LPCOMP_ANADETECT_ANADETECT_Up << LPCOMP_ANADETECT_ANADETECT_Pos;
    NRF_LPCOMP->INTENSET = LPCOMP_INTENSET_UP_Msk | LPCOMP_INTENSET_DOWN_Msk;
    NVIC_SetPriority(COMP_LPCOMP_IRQn, 1);
    NVIC_EnableIRQ(COMP_LPCOMP_IRQn);
    NRF_LPCOMP->ENABLE = LPCOMP_ENABLE_ENABLE_Enabled << LPCOMP_ENABLE_ENABLE_Pos;
    NRF_LPCOMP->TASKS_START = 1;
    while (!NRF_LPCOMP->EVENTS_READY) { }
    NRF_LPCOMP->EVENTS_READY = 0;
    state = IDLE;
}

void arm_poll(void)
{
    if (state == IDLE && up_flag) {
        up_flag = 0;
        down_flag = 0;
        h01_runlog.limit_events++;
        state = PENDING;
        hw_timeout_set(LPCOMP_PERSIST_TICKS);
    } else if (state == PENDING && down_flag) {
        down_flag = 0;
        up_flag = 0;
        state = IDLE;                              /* crossing did not persist: cancel */
        NRF_RTC1->INTENCLR = RTC_INTENCLR_COMPARE1_Msk;
        hw_timeout_flag = 0;
    } else if (state == PENDING && hw_timeout_flag) {
        if (above()) {
            mk_pulse_det();
            uint32_t t = up_t + LPCOMP_PERSIST_TICKS;
            h01_runlog.captures++;
            adc_capture(FS_POST, post, N_POST);
            feat_in_t in = { .hist = HIST_NONE, .post = post, .n_post = N_POST,
                             .fs_post = (float)FS_POST, .noise_sigma = NOISE_SIGMA_COUNTS };
            report_detection(t, &in);
            state = REFRACTORY;
            hw_timeout_set((uint32_t)(REFRACT_S * 32768.0f));
        } else {
            state = IDLE;
        }
        up_flag = down_flag = 0;
    } else if (state == REFRACTORY && hw_timeout_flag) {
        if (above()) {
            hw_timeout_set(3277u);                  /* still above: look again in 100 ms */
        } else {
            up_flag = down_flag = 0;
            state = IDLE;
        }
    }
}
#endif
