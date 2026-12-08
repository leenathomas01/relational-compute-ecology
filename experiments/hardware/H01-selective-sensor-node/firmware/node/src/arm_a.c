/*
 * Arm A — conventional continuously sampled digital sensing.
 * RTC2 TICK at 1024 Hz -> PPI -> SAADC SAMPLE; EasyDMA writes blocks of 32 samples zero-copy
 * into an 8 s ring; the CPU wakes once per block and runs the detector on every sample. The
 * ring provides a continuously maintained pre-trigger history; the post-trigger window comes
 * from the same stream. UNTESTED ON HARDWARE.
 */
#include "config.h"
#if ARM == ARM_A
#include "hw.h"
#include "adc.h"
#include "node.h"
#include "detector.h"
#include "ringutil.h"

#define RING_N   (FS_A * RING_SECONDS)
#define NBLOCKS  (RING_N / BLOCK_A)
#define PRE_N    ((RING_SECONDS - 1u) * FS_A)
#define TICKS_PER_SAMPLE (32768u / FS_A)

static int16_t ring[RING_N] __attribute__((aligned(4)));
static int16_t pre[PRE_N];
static int16_t post[N_POST];
static det_cfg_t cfg;
static det_state_t st;
static volatile uint32_t blocks_done, t_block_end;
static uint32_t processed;
static uint8_t pending;
static uint32_t pending_abs, pending_t;

static void on_block(uint32_t i)
{
    (void)i;
    t_block_end = hw_now_ticks();
    blocks_done++;
}

void arm_init(void)
{
    det_config(&cfg, (float)FS_A, TAU_B_S, TAU_P_S, DELTA_COUNTS, HYST_COUNTS, P_TRIP, P_HYST,
               REFRACT_S, PROTECT_BASELINE);
    adc_stream_start(FS_A, ring, BLOCK_A, NBLOCKS, on_block);
}

void arm_poll(void)
{
    while (processed < blocks_done) {
        uint32_t b = processed % NBLOCKS;
        uint32_t lag_blocks = blocks_done - 1u - processed;
        for (uint32_t j = 0; j < BLOCK_A; j++) {
            int32_t x = ring[b * BLOCK_A + j];
            if (processed == 0 && j == 0) det_reset(&st, x);
            if (det_step(&cfg, &st, x) && !pending) {
                mk_pulse_det();
                pending = 1;
                pending_abs = processed * BLOCK_A + j;
                pending_t = t_block_end - ((BLOCK_A - 1u - j) + lag_blocks * BLOCK_A) * TICKS_PER_SAMPLE;
            }
        }
        processed++;
        h01_runlog.blocks++;
        if (pending && blocks_done * BLOCK_A >= pending_abs + N_POST) {
            uint32_t n_pre = pending_abs < PRE_N ? pending_abs : PRE_N;
            ring_copy_before(ring, RING_N, pending_abs, n_pre, pre);
            ring_copy_before(ring, RING_N, pending_abs + N_POST, N_POST, post);
            feat_in_t in = { .hist = HIST_RING, .pre = pre, .n_pre = n_pre, .fs_pre = (float)FS_A,
                             .post = post, .n_post = N_POST, .fs_post = (float)FS_POST,
                             .noise_sigma = NOISE_SIGMA_COUNTS };
            report_detection(pending_t, &in);
            pending = 0;
        }
    }
}
#endif
