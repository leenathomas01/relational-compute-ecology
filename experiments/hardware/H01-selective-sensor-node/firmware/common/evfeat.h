/*
 * H01 downstream event characterization (portable C). Identical code runs in every arm after a
 * detection; arms differ only in which pre-trigger history they can supply.
 *
 * Input: a post-trigger capture at fs_post (1024 Hz, 512 samples) plus ONE of:
 *   HIST_RING   pre-trigger samples from a continuously maintained digital buffer
 *   HIST_TRACE  two analog trace readings (tau ~1 s and ~5 s) taken at wake
 *   HIST_STATE  the digital detector's running baseline only (arm B-adc-lp)
 *   HIST_NONE   nothing before the trigger
 * Output: baseline, amplitude, onset offset (trigger - onset), rise time, duration, slow flag,
 * precursor score, and flags saying how each quantity was obtained (so the analysis can score
 * information loss per history type rather than silently mixing methods).
 * UNTESTED ON HARDWARE.
 */
#ifndef H01_EVFEAT_H
#define H01_EVFEAT_H
#include <stdint.h>

typedef enum { HIST_NONE = 0, HIST_STATE = 1, HIST_TRACE = 2, HIST_RING = 3 } hist_t;

#define FEAT_BASELINE_FROM_PRE   0x01u
#define FEAT_BASELINE_FROM_TRACE 0x02u
#define FEAT_BASELINE_FROM_STATE 0x04u
#define FEAT_BASELINE_FROM_TAIL  0x08u
#define FEAT_BASELINE_UNKNOWN    0x10u
#define FEAT_ONSET_FROM_PRE      0x20u   /* onset located in pre-trigger samples */
#define FEAT_ONSET_EXTRAPOLATED  0x40u   /* onset inferred from post-trigger rise */
#define FEAT_PRECURSOR_VALID     0x80u

typedef struct {
    hist_t         hist;
    const int16_t *pre;      uint32_t n_pre;   float fs_pre;   /* HIST_RING: oldest first */
    const int16_t *post;     uint32_t n_post;  float fs_post;  /* post[0] = first sample after trigger */
    int32_t        trace_fast, trace_slow;                      /* HIST_TRACE, ADC counts */
    int32_t        state_baseline;                              /* HIST_STATE, ADC counts */
    int32_t        noise_sigma;                                 /* counts, from calibration */
} feat_in_t;

typedef struct {
    int32_t  baseline;        /* counts */
    int32_t  amplitude;       /* counts above baseline (smoothed peak) */
    int32_t  onset_offset_ms; /* trigger time - estimated onset time (>= 0 typically) */
    int32_t  rise_ms;         /* 10-90 % */
    int32_t  duration_ms;     /* time above 50 % within the capture (lower bound if truncated) */
    int32_t  precursor;       /* counts: mean[-6 s, -1 s] - long baseline (ring) or trace_fast - trace_slow */
    uint8_t  slow;            /* rise_ms > 300 */
    uint8_t  truncated;       /* event still above 50 % at end of capture */
    uint8_t  flags;
} feat_out_t;

void feat_compute(const feat_in_t *in, feat_out_t *out);

#endif
