/*
 * H01 node build-time configuration. One firmware image per arm/variant; the image hash is
 * recorded in the run manifest. Override any value on the make command line, e.g.
 *   make ARM=ARM_B_LP FS_B=256 DELTA_COUNTS=205 COMMS=COMMS_EVENT
 * Default numeric values are DESIGN NOMINALS, not tuned values: tuning on the tuning split
 * (docs/METRICS_AND_CRITERIA.md) replaces them, and the tuned values go into the preregistration.
 */
#ifndef H01_CONFIG_H
#define H01_CONFIG_H

/* ---- arm selection ---- */
#define ARM_A        1   /* continuous 1024 Hz, CPU processes every DMA block */
#define ARM_B_LP     2   /* RTC->PPI per-sample START/SAMPLE/STOP, SAADC limit wakes, no history */
#define ARM_B_RING   3   /* RTC->PPI sampling into a DMA ring, CPU per block, digital history */
#define ARM_C        4   /* analog comparator + persistence wake; history per C_HIST */
#define ARM_SOD      5   /* send-on-delta / periodic transmission study (no detection) */
#define ARM_FLOOR    6   /* do-nothing floor: System ON idle + RTC only (step K0) */
#define ARM_B_LPCOMP 7   /* on-chip LPCOMP wake + timed persistence check (step K5 and arm-B candidate) */
#ifndef ARM
#define ARM ARM_A
#endif

/* arm C pre-trigger history. Preprocessor constants (an enum would evaluate as 0 inside #if);
 * values equal hist_t in evfeat.h: HIST_NONE 0, HIST_TRACE 2, HIST_RING 3. */
#define CHIST_NONE  0
#define CHIST_TRACE 2
#define CHIST_RING  3
#ifndef C_HIST
#define C_HIST CHIST_TRACE
#endif

/* ---- communication option ---- */
#define COMMS_NONE      0   /* detections logged in RAM and marked on GPIO only */
#define COMMS_EVENT     1   /* one acknowledged event report per detection */
#define COMMS_PERIODIC  2   /* ARM_SOD only: periodic blocks of samples */
#define COMMS_SOD       3   /* ARM_SOD only: send-on-delta via SAADC limits */
#ifndef COMMS
#define COMMS COMMS_NONE
#endif

/* ---- sampling ---- */
#define FS_A            1024u   /* arm A rate (RTC prescaler 31) */
#ifndef FS_B
#define FS_B            256u    /* arms B and C-ring: 1024, 512, 256 or 128 (tuned) */
#endif
#define FS_POST         1024u   /* post-trigger capture rate, every arm */
#define N_POST          512u    /* post-trigger capture length (0.5 s) */
#define BLOCK_A         32u
#ifndef BLOCK_RING
#define BLOCK_RING      16u     /* B-ring/C-ring block: 62.5 ms at 256 Hz -> latency bound */
#endif
#define RING_SECONDS    8u

/* ---- detector (ADC counts: gain 1/2, internal 0.6 V reference, 12 bit -> 0.293 mV/count) ---- */
#ifndef DELTA_COUNTS
#define DELTA_COUNTS    205     /* 60 mV design nominal; set from the measured arm-C trip level */
#endif
#define HYST_COUNTS     58      /* 17 mV, mirrors the TLV3691 internal hysteresis */
#define TAU_B_S         10.0f
#define TAU_P_S         0.020f
#define P_TRIP          0.632f
#define P_HYST          0.00567f /* 17 mV / 3.0 V */
#define REFRACT_S       0.300f
#ifndef PROTECT_BASELINE
#define PROTECT_BASELINE 0      /* 1 = event-protected digital baseline (variant B*) */
#endif
#define NOISE_SIGMA_COUNTS 68   /* 20 mV; replaced by the calibrated value */

/* ---- B-adc-lp ---- */
#ifndef B_LP_BASELINE_HZ
#define B_LP_BASELINE_HZ 1u                 /* sparse baseline/limit update rate: 1, 4 or 16 Hz
                                               (digital optimization budget, audit 2026-12-09) */
#endif
#define B_LP_BASELINE_PERIOD_TICKS (32768u / B_LP_BASELINE_HZ)
#define B_LP_CANDIDATE_MAX_SAMPLES 64u      /* leave candidate mode after this many samples
                                               without a decision (p decayed) */

/* ---- B-LPCOMP (on-chip low-power comparator) ---- */
#ifndef LPCOMP_PSEL
#define LPCOMP_PSEL     4u                  /* AIN4 = P0.28: second connection to S (SAADC keeps AIN0) */
#endif
#ifndef LPCOMP_REFSEL
#define LPCOMP_REFSEL   9u                  /* Ref3_16Vdd: 0.5625 V at 3.0 V (fixed threshold; see docs) */
#endif
#ifndef LPCOMP_HYST
#define LPCOMP_HYST     0u                  /* 1 = 50 mV on-chip hysteresis */
#endif
#define LPCOMP_PERSIST_TICKS 655u           /* 20 ms strict persistence (any DOWN cancels) */

/* ---- node clock marker (independent node-clock synchronization, audit 2026-12-09) ---- */
#ifndef CLOCK_MARK
#define CLOCK_MARK      1                   /* hardware-timed toggle of PIN_MK_CLOCK every period */
#endif
#define CLOCK_MARK_PERIOD_TICKS 327680u     /* 10 s of RTC1 ticks */

/* ---- send-on-delta ---- */
#ifndef SOD_DELTA_COUNTS
#define SOD_DELTA_COUNTS 68                 /* 1 sigma; swept in the SOD study */
#endif
#define SOD_FS            128u
#define SOD_HEARTBEAT_S   10u               /* keyframe if nothing sent for this long */
#define PERIODIC_DECIM    1u                /* periodic: send every sample at SOD_FS, 8 per packet */

/* ---- radio ---- */
#define NODE_ID           1u
#define RADIO_MAX_RETRIES 3u
#define RADIO_ACK_TIMEOUT_TICKS 20u         /* ~610 us of RTC1 ticks */

#endif
