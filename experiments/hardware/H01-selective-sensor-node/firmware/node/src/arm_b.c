/*
 * Arm B — optimized event-driven microcontroller sensing, two implementations:
 *
 * ARM_B_LP   (no pre-trigger history) RTC2 TICK -> START, STARTED -> SAMPLE, END -> STOP, all by
 *            PPI with a one-sample buffer, so the CPU and EasyDMA stay idle between samples. The
 *            SAADC's hardware limit (CH0 LIMITH = baseline + delta + hyst) wakes the CPU; the CPU
 *            then runs the detector on every sample ("candidate mode") until it fires or the
 *            persistence state decays. The baseline is updated B_LP_BASELINE_HZ times per second
 *            (1, 4 or 16 Hz) from a single sample (sparse EWMA with the same tau_b). Its noise is
 *            larger than a continuous baseline's (docs/ARMS_AND_BLOCK_DIAGRAMS.md, audit section). After a detection a 512-sample capture at
 *            1024 Hz feeds the shared feature code; the only history is the baseline state.
 *
 * ARM_B_RING (digital pre-trigger history) RTC2 TICK -> SAMPLE into an 8 s EasyDMA ring in
 *            blocks of BLOCK_RING; the CPU wakes per block (block length bounds latency) and runs
 *            the detector. After a detection the stream pauses for the 1024 Hz post capture and
 *            then resumes (the 0.5 s gap is logged; schedules keep events >= 0.8 s apart).
 *
 * The confirmatory arm B is whichever variant (and f_s) has the lowest measured energy among
 * those that pass the quality gate on the tuning split. UNTESTED ON HARDWARE.
 */
#include "config.h"
#if ARM == ARM_B_LP || ARM == ARM_B_RING
#include "hw.h"
#include "adc.h"
#include "node.h"
#include "detector.h"
#include "ringutil.h"

static det_cfg_t cfg;
static det_state_t st;
static int16_t post[N_POST];

static void capture_and_report(uint32_t t_trig, feat_in_t *in)
{
    h01_runlog.captures++;
    adc_capture(FS_POST, post, N_POST);
    in->post = post;
    in->n_post = N_POST;
    in->fs_post = (float)FS_POST;
    in->noise_sigma = NOISE_SIGMA_COUNTS;
    report_detection(t_trig, in);
}

#if ARM == ARM_B_LP
static volatile uint8_t limit_flag, fire_flag, cand_active;
static volatile uint32_t cand_samples, fire_t;
static uint32_t a_sparse_q16;

static int16_t limit_hi(void)
{
    int32_t h = det_baseline(&st) + DELTA_COUNTS + HYST_COUNTS;
    return (int16_t)(h > 32767 ? 32767 : h);
}

static void on_limit(void)
{
    h01_runlog.limit_events++;
    if (cand_active) return;
    adc_lp_limit_irq(0, 0);
    cand_active = 1;
    cand_samples = 0;
    limit_flag = 1;
    adc_lp_candidate(1);
}

static void on_sample(int16_t x)        /* SAADC IRQ context, candidate mode only */
{
    cand_samples++;
    if (det_step(&cfg, &st, x)) {
        mk_pulse_det();
        fire_t = hw_now_ticks();
        fire_flag = 1;
        adc_lp_candidate(0);
        return;
    }
    if (cand_samples >= B_LP_CANDIDATE_MAX_SAMPLES && !st.c1 && st.p_q16 < 3277u) {
        adc_lp_candidate(0);             /* no decision: back to limit-only operation */
        cand_active = 0;
        adc_lp_set_limits(-32768, limit_hi());
        adc_lp_limit_irq(1, 0);
    }
}

void arm_init(void)
{
    det_config(&cfg, (float)FS_B, TAU_B_S, TAU_P_S, DELTA_COUNTS, HYST_COUNTS, P_TRIP, P_HYST,
               REFRACT_S, PROTECT_BASELINE);
    /* sparse baseline: one sample per update period -> a = exp(-1 / (B_LP_BASELINE_HZ * tau_b)).
     * (Before the 2026-12-09 audit the coefficient was hard-wired to 1 Hz.) */
    det_cfg_t c1;
    det_config(&c1, (float)B_LP_BASELINE_HZ, TAU_B_S, TAU_P_S, 0, 0, P_TRIP, P_HYST, 0.0f, 0);
    a_sparse_q16 = c1.a_b_q16;
    det_reset(&st, adc_single(AIN_S, 0));
    adc_lp_start(FS_B, -32768, limit_hi(), on_limit, on_sample);
    hw_timeout_set(B_LP_BASELINE_PERIOD_TICKS);
}

void arm_poll(void)
{
    if (limit_flag) { limit_flag = 0; h01_runlog.candidates++; }
    if (hw_timeout_flag) {
        if (!cand_active) {
            det_sparse_baseline(&st, adc_lp_last(), a_sparse_q16);
            adc_lp_set_limits(-32768, limit_hi());
        }
        hw_timeout_set(B_LP_BASELINE_PERIOD_TICKS);
    }
    if (fire_flag) {
        fire_flag = 0;
        adc_lp_stop();
        feat_in_t in = { .hist = HIST_STATE, .state_baseline = det_baseline(&st) };
        capture_and_report(fire_t, &in);
        cand_active = 0;
        adc_lp_start(FS_B, -32768, limit_hi(), on_limit, on_sample);
    }
}

#else /* ARM_B_RING */

#define RING_N   (FS_B * RING_SECONDS)
#define NBLOCKS  (RING_N / BLOCK_RING)
#define PRE_N    ((RING_SECONDS - 1u) * FS_B)
#define TICKS_PER_SAMPLE (32768u / FS_B)

static int16_t ring[RING_N] __attribute__((aligned(4)));
static int16_t pre[PRE_N];
static volatile uint32_t blocks_done, t_block_end;
static uint32_t processed, abs_offset;

static void on_block(uint32_t i) { (void)i; t_block_end = hw_now_ticks(); blocks_done++; }

static void stream_start(void)
{
    blocks_done = 0;
    processed = 0;
    adc_stream_start(FS_B, ring, BLOCK_RING, NBLOCKS, on_block);
}

void arm_init(void)
{
    det_config(&cfg, (float)FS_B, TAU_B_S, TAU_P_S, DELTA_COUNTS, HYST_COUNTS, P_TRIP, P_HYST,
               REFRACT_S, PROTECT_BASELINE);
    det_reset(&st, adc_single(AIN_S, 0));
    stream_start();
}

void arm_poll(void)
{
    while (processed < blocks_done) {
        uint32_t b = processed % NBLOCKS;
        uint32_t lag = blocks_done - 1u - processed;
        for (uint32_t j = 0; j < BLOCK_RING; j++) {
            if (det_step(&cfg, &st, ring[b * BLOCK_RING + j])) {
                mk_pulse_det();
                uint32_t abs_i = processed * BLOCK_RING + j + 1u;
                uint32_t t = t_block_end - ((BLOCK_RING - 1u - j) + lag * BLOCK_RING) * TICKS_PER_SAMPLE;
                uint32_t n_pre = abs_i < PRE_N ? abs_i : PRE_N;
                ring_copy_before(ring, RING_N, abs_i, n_pre, pre);
                adc_stream_stop();
                feat_in_t in = { .hist = HIST_RING, .pre = pre, .n_pre = n_pre, .fs_pre = (float)FS_B };
                capture_and_report(t, &in);
                abs_offset += processed * BLOCK_RING;
                stream_start();          /* history restarts; the gap is visible in the log */
                return;
            }
        }
        processed++;
        h01_runlog.blocks++;
    }
}
#endif
#endif
