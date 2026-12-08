/* PLACEHOLDER schedule so the fixture firmware builds. Real runs replace this file with the
 * output of: python3 -m h01.stimulus header --schedule <schedule.json> --calibration <cal.json>
 * (tools/README.md). Two strong events, base noise, flat baseline, no deaf windows,
 * identity-like calibration (0..1.5 V at S -> PWM compare 0..1000). NOT A RUN SCHEDULE. */
#ifndef H01_SCHEDULE_GEN_H
#define H01_SCHEDULE_GEN_H
#include "stim_synth.h"
#define STIM_SEED 1u
#define SCHEDULE_CRC32 0u
#define STIM_N_EV 2u
static const stim_event_t stim_events[STIM_N_EV] = {
    { 40000u, 200000, 20u, 800u, 20u, 0, 0u, 1u, EV_STRONG, 0u },
    { 80000u, 200000, 20u, 800u, 20u, 0, 0u, 2u, EV_STRONG, 0u },
};
#define STIM_N_NS 1u
static const stim_noise_seg_t stim_noise[STIM_N_NS] = { { 0u, 98000 } };
#define STIM_N_BP 1u
static const stim_base_pt_t stim_base[STIM_N_BP] = { { 0u, 500000 } };
#define N_DEAF 0u
static const uint32_t deaf_windows[1][2] = { { 0u, 0u } };
#define CAL_N 2u
static const int32_t cal_uv[CAL_N] = { 0, 1500000 };
static const uint16_t cal_cmp[CAL_N] = { 0u, 1000u };
#endif
