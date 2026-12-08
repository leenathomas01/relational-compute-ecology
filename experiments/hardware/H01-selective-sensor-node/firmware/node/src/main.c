/*
 * H01 node firmware entry point.
 *
 * PROTOTYPE FIRMWARE FOR A PROPOSED EXPERIMENT. It has been compiled with arm-none-eabi-gcc
 * (see ../README.md for the exact command and result) but has NEVER RUN ON HARDWARE. Expect
 * bring-up bugs; characterization steps K0-K6 in docs/POWER_MEASUREMENT.md are designed to find
 * them before any comparison run.
 */
#include <string.h>
#include "hw.h"
#include "node.h"
#include "radio.h"
#include "h01_protocol.h"

h01_runlog_t h01_runlog;
static uint16_t seq;

uint16_t next_seq(void) { return ++seq; }

void report_detection(uint32_t t_trigger, const feat_in_t *in)
{
    feat_out_t f;
    feat_compute(in, &f);
    h01_runlog_t *L = &h01_runlog;
    uint8_t attempts = 0;
#if COMMS == COMMS_EVENT
    h01_event_pkt_t p;
    p.h.type = PKT_EVENT;
    p.h.node_id = NODE_ID;
    p.h.seq = next_seq();
    p.h.node_ticks = t_trigger;
    p.channel = 0;
    p.hist_flags = (uint8_t)((in->hist & 0x0Fu) | ((f.flags >> 4) << 4));
    p.baseline = (int16_t)f.baseline;
    p.amplitude = (int16_t)f.amplitude;
    p.onset_offset_ms = (int16_t)f.onset_offset_ms;
    p.rise_ms = (f.rise_ms < 0) ? (uint16_t)0xFFFFu : (uint16_t)f.rise_ms;
    p.duration_ms = (uint16_t)f.duration_ms;
    p.precursor = (int16_t)f.precursor;
    attempts = (uint8_t)radio_send(&p, sizeof p, p.h.seq, RADIO_MAX_RETRIES + 1u);
    L->tx_attempts = radio_tx_attempts;
    L->tx_failures = radio_tx_failures;
    L->tx_bytes_ota = radio_tx_bytes_ota;
#endif
    if (L->n_det < LOG_N) {
        det_record_t *r = &L->rec[L->n_det];
        r->t_trigger = t_trigger;
        r->f = f;
        r->hist = (uint8_t)in->hist;
        r->tx_attempts = attempts;
    } else {
        L->n_dropped_log++;
    }
    L->n_det++;
}

int main(void)
{
    memset(&h01_runlog, 0, sizeof h01_runlog);
    h01_runlog.magic = 0x48303152u;
    h01_runlog.arm = ARM;
    h01_runlog.c_hist = C_HIST;
    h01_runlog.comms = COMMS;
    h01_runlog.fs_b = FS_B;
    h01_runlog.delta_counts = DELTA_COUNTS;
    hw_init();
#if COMMS != COMMS_NONE
    radio_init();
#endif
    arm_init();
    for (;;) {
        arm_poll();
        hw_sleep();
        h01_runlog.wakes++;
    }
}
