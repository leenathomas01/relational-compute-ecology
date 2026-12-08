/*
 * H01 digital detector rule (portable C), used by arms A and B.
 *
 * The rule is the digital counterpart of the arm-C analog front end:
 *   baseline  b[n] = a_b * b[n-1] + (1 - a_b) * x[n-1]            (tau_b, first-order)
 *   indicator c1 with hysteresis: on if x - b > delta + hyst, off if x - b < delta - hyst
 *   persistence p[n] = c1 + (p[n-1] - c1) * a_p                     (tau_p, first-order)
 *   fire when p rises above p_trip + p_hyst (re-arm when p < p_trip - p_hyst), subject to a
 *   refractory period after each fire.
 * Fixed-point: samples are signed ADC counts; baseline in Q8 counts; p in Q16 (65536 = 1).
 * simulation/behavioral_compare.py implements the same rule in floating point.
 * Option protect_baseline freezes the baseline while c1 is on or during refractory (an
 * event-protected baseline that the analog front end does not have; reported as a variant).
 *
 * UNTESTED ON HARDWARE.
 */
#ifndef H01_DETECTOR_H
#define H01_DETECTOR_H
#include <stdint.h>

typedef struct {
    int32_t  delta;          /* threshold above baseline, ADC counts */
    int32_t  hyst;           /* comparator hysteresis half-width, ADC counts */
    uint32_t a_b_q16;        /* exp(-1/(fs*tau_b)) in Q16 */
    uint32_t a_p_q16;        /* exp(-1/(fs*tau_p)) in Q16 */
    uint32_t p_trip_q16;     /* 0.632 -> 41419 */
    uint32_t p_hyst_q16;     /* 17 mV / 3 V -> 371 */
    uint32_t refract;        /* samples */
    uint8_t  protect_baseline;
} det_cfg_t;

typedef struct {
    int64_t  base_q8;
    int32_t  prev_x;
    uint32_t p_q16;
    uint32_t since_fire;
    uint8_t  c1, c2, primed;
    /* counters for the run log */
    uint32_t n_samples, n_c1_rises, n_fires;
} det_state_t;

void    det_config(det_cfg_t *c, float fs_hz, float tau_b_s, float tau_p_s, int32_t delta,
                   int32_t hyst, float p_trip, float p_hyst, float refract_s, int protect);
void    det_reset(det_state_t *s, int32_t x0);
/* Process one sample; returns 1 if the detector fires on this sample. */
int     det_step(const det_cfg_t *c, det_state_t *s, int32_t x);
/* Update only the baseline with a sparse sample taken every `every` nominal samples
 * (used by arm B-adc-lp while it is not sampling densely). a_sparse_q16 = exp(-every/(fs tau_b)). */
void    det_sparse_baseline(det_state_t *s, int32_t x, uint32_t a_sparse_q16);
int32_t det_baseline(const det_state_t *s);   /* counts, rounded */

#endif
