/*
 * Arm C — analog comparator + persistence front end with event-triggered ADC.
 *
 * Idle: the MCU sleeps in System ON with RTC1 running; the persistence comparator output drives
 * PIN_C_WAKE, configured with SENSE=High and latched DETECT, which raises the GPIOTE PORT event
 * (PS: 2.36 uA idle with PORT wake vs 17.37 uA with a GPIOTE IN channel, both full retention).
 * On wake: DET marker, optional reading of the two analog trace capacitors (C_HIST = HIST_TRACE),
 * 512-sample capture at 1024 Hz, shared feature code, optional event report. Refractory: SENSE is
 * disabled for REFRACT_S and re-armed only once the wake line has returned low.
 *
 * C_HIST = HIST_RING additionally runs a continuous SAADC ring at FS_B (no detection) to supply a
 * digital pre-trigger buffer — the "continuously maintained digital buffer" comparison point.
 * C_HIST = HIST_NONE supplies nothing before the trigger.
 * UNTESTED ON HARDWARE.
 */
#include "config.h"
#if ARM == ARM_C
#include "hw.h"
#include "adc.h"
#include "node.h"
#include "ringutil.h"

#if C_HIST != CHIST_NONE && C_HIST != CHIST_TRACE && C_HIST != CHIST_RING
#error "C_HIST must be CHIST_NONE (0), CHIST_TRACE (2) or CHIST_RING (3)"
#endif
_Static_assert(CHIST_NONE == HIST_NONE && CHIST_TRACE == HIST_TRACE && CHIST_RING == HIST_RING,
               "config.h history constants must match hist_t");

static int16_t post[N_POST];
static volatile uint8_t wake_flag;
static volatile uint32_t wake_t;
static uint8_t refractory;

#if C_HIST == CHIST_RING
#define RING_N   (FS_B * RING_SECONDS)
#define NBLOCKS  (RING_N / BLOCK_RING)
#define PRE_N    ((RING_SECONDS - 1u) * FS_B)
static int16_t ring[RING_N] __attribute__((aligned(4)));
static int16_t pre[PRE_N];
static volatile uint32_t blocks_done;
static void on_block(uint32_t i) { (void)i; blocks_done++; h01_runlog.blocks++; }
static void ring_start(void) { blocks_done = 0; adc_stream_start(FS_B, ring, BLOCK_RING, NBLOCKS, on_block); }
#endif

static void sense(int on)
{
    uint32_t cnf = (GPIO_PIN_CNF_DIR_Input << GPIO_PIN_CNF_DIR_Pos) |
                   (GPIO_PIN_CNF_INPUT_Connect << GPIO_PIN_CNF_INPUT_Pos) |
                   (GPIO_PIN_CNF_PULL_Disabled << GPIO_PIN_CNF_PULL_Pos);
    if (on) cnf |= GPIO_PIN_CNF_SENSE_High << GPIO_PIN_CNF_SENSE_Pos;
    NRF_P1->PIN_CNF[PIN_C_WAKE] = cnf;
    NRF_P1->LATCH = 1u << PIN_C_WAKE;            /* write 1 to clear */
}

void GPIOTE_IRQHandler(void)
{
    if (NRF_GPIOTE->EVENTS_PORT) {
        NRF_GPIOTE->EVENTS_PORT = 0;
        if (NRF_P1->LATCH & (1u << PIN_C_WAKE)) {
            wake_t = hw_now_ticks();
            sense(0);
            wake_flag = 1;
        }
    }
}

void arm_init(void)
{
    NRF_P1->DETECTMODE = GPIO_DETECTMODE_DETECTMODE_LDETECT << GPIO_DETECTMODE_DETECTMODE_Pos;
    NRF_P1->PIN_CNF[PIN_C_CLR] = (GPIO_PIN_CNF_DIR_Input << GPIO_PIN_CNF_DIR_Pos) |
                                 (GPIO_PIN_CNF_INPUT_Disconnect << GPIO_PIN_CNF_INPUT_Pos);
    NRF_GPIOTE->EVENTS_PORT = 0;
    NRF_GPIOTE->INTENSET = GPIOTE_INTENSET_PORT_Msk;
    NVIC_SetPriority(GPIOTE_IRQn, 1);
    NVIC_EnableIRQ(GPIOTE_IRQn);
#if C_HIST == CHIST_RING
    ring_start();
#endif
    sense(1);
}

void arm_poll(void)
{
    if (wake_flag) {
        wake_flag = 0;
        mk_pulse_det();
        feat_in_t in = { .hist = (hist_t)C_HIST };
#if C_HIST == CHIST_TRACE
        in.trace_fast = adc_single(AIN_TR1, 1);
        in.trace_slow = adc_single(AIN_TR2, 1);
        h01_runlog.trace_reads += 2;
#elif C_HIST == CHIST_RING
        uint32_t abs_i = blocks_done * BLOCK_RING;    /* block granularity: <= 62.5 ms at 256 Hz */
        uint32_t n_pre = abs_i < PRE_N ? abs_i : PRE_N;
        ring_copy_before(ring, RING_N, abs_i, n_pre, pre);
        adc_stream_stop();
        in.pre = pre;
        in.n_pre = n_pre;
        in.fs_pre = (float)FS_B;
#endif
        h01_runlog.captures++;
        adc_capture(FS_POST, post, N_POST);
        in.post = post;
        in.n_post = N_POST;
        in.fs_post = (float)FS_POST;
        in.noise_sigma = NOISE_SIGMA_COUNTS;
        report_detection(wake_t, &in);
#if C_HIST == CHIST_RING
        ring_start();
#endif
        refractory = 1;
        hw_timeout_set((uint32_t)(REFRACT_S * 32768.0f));
    }
    if (refractory && hw_timeout_flag) {
        if (NRF_P1->IN & (1u << PIN_C_WAKE)) {
            hw_timeout_set(3277u);                     /* still high: look again in 100 ms */
        } else {
            refractory = 0;
            sense(1);
        }
    }
}
#endif
