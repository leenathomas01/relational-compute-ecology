/* H01 node: shared declarations for the arm implementations. UNTESTED ON HARDWARE. */
#ifndef H01_NODE_H
#define H01_NODE_H
#include <stdint.h>
#include "config.h"
#include "evfeat.h"

#define LOG_N 256u

typedef struct {
    uint32_t   t_trigger;        /* RTC1 ticks */
    feat_out_t f;
    uint8_t    hist;
    uint8_t    tx_attempts;      /* 0 = not sent or failed */
} det_record_t;

/* Retained in RAM and read out with a debugger AFTER the measurement window (symbol h01_runlog;
 * tools/h01/readout.py). Nothing here is transmitted during measurement unless COMMS says so. */
typedef struct {
    uint32_t magic;              /* 0x48303152 'H01R' */
    uint32_t arm, c_hist, comms, fs_b, delta_counts;
    uint32_t wakes, limit_events, candidates, captures, blocks, trace_reads;
    uint32_t n_det, n_dropped_log;
    uint32_t tx_attempts, tx_failures, tx_bytes_ota, sod_sent, sod_keyframes;
    uint32_t clock_mark_t0_ticks, clock_mark_period_ticks;   /* edge k at t0 + k * period */
    det_record_t rec[LOG_N];
} h01_runlog_t;

/* Layout is decoded by tools/h01/readout.py; keep these in step with it. */
_Static_assert(sizeof(feat_out_t) == 28, "feat_out_t layout changed: update readout.py");
_Static_assert(sizeof(det_record_t) == 36, "det_record_t layout changed: update readout.py");
_Static_assert(sizeof(h01_runlog_t) == 21 * 4 + LOG_N * 36, "runlog layout changed: update readout.py");

extern h01_runlog_t h01_runlog;

void arm_init(void);
void arm_poll(void);             /* called from the main loop after every wake */
void report_detection(uint32_t t_trigger, const feat_in_t *in);
uint16_t next_seq(void);

#endif
