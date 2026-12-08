/*
 * H01 deterministic stimulus synthesizer (portable C, no hardware dependencies).
 *
 * The fixture firmware calls stim_next() once per stimulus tick (4000 ticks/s) and maps the
 * returned value (microvolts referred to the sensor node S, before optical calibration) to a
 * PWM compare value. tools/h01/stimulus.py implements the same integer arithmetic, so the
 * commanded waveform can be reproduced bit-exactly on a PC from (schedule, seed);
 * tests/test_firmware_common.py checks this by compiling this file for the host.
 *
 * UNTESTED ON HARDWARE. Part of a proposed design, not a validated instrument.
 */
#ifndef H01_STIM_SYNTH_H
#define H01_STIM_SYNTH_H
#include <stdint.h>

#define STIM_TICK_HZ 4000u

typedef enum {
    EV_STRONG = 1, EV_NOMINAL = 2, EV_WEAK = 3, EV_SLOW = 4, EV_VERY_SLOW = 5,
    EV_NUISANCE = 6, EV_BURST_MEMBER = 7
} stim_class_t;

/* One stimulus event: trapezoid (rise/hold/fall) of amplitude amp_uv, optionally preceded by a
 * precursor step of pre_amp_uv lasting pre_ticks and ending at the event onset. Events in a
 * schedule are sorted by onset and must not overlap (including precursors). */
typedef struct {
    uint32_t onset;        /* tick of event onset (start of rise) */
    int32_t  amp_uv;       /* peak amplitude above baseline */
    uint32_t rise, hold, fall;   /* ticks; rise/fall >= 1 */
    int32_t  pre_amp_uv;   /* precursor amplitude (0 = none) */
    uint32_t pre_ticks;    /* precursor duration, ends at onset */
    uint16_t event_id;
    uint8_t  cls;          /* stim_class_t */
    uint8_t  burst_id;     /* 0 = not in a burst */
} stim_event_t;

/* Piecewise-constant noise scale: from tick `start`, noise sigma = sigma_uv (white, per tick). */
typedef struct { uint32_t start; int32_t sigma_uv; } stim_noise_seg_t;

/* Piecewise-linear baseline: value at tick `t` interpolates between breakpoints. */
typedef struct { uint32_t t; int32_t uv; } stim_base_pt_t;

typedef struct {
    const stim_event_t     *ev;  uint32_t n_ev;
    const stim_noise_seg_t *ns;  uint32_t n_ns;
    const stim_base_pt_t   *bp;  uint32_t n_bp;
    uint32_t seed;
    /* state */
    uint32_t tick, i_ev, i_ns, i_bp, rng;
} stim_t;

void     stim_init(stim_t *s);
int32_t  stim_next(stim_t *s);            /* value for the current tick, then advance */
uint32_t stim_rng_next(uint32_t *state);  /* xorshift32, exposed for tests */
int32_t  stim_gauss_unit_q16(uint32_t *state); /* approx N(0,1) in Q16 (Irwin-Hall, n=4) */

#endif
