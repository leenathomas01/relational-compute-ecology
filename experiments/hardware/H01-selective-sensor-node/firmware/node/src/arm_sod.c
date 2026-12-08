/*
 * Send-on-delta study firmware (separately testable communication option) and the do-nothing
 * floor firmware.
 *
 * ARM_SOD + COMMS_SOD: the SAADC samples S at SOD_FS in low-power single-sample mode; its
 *   hardware window (CH0 LIMITL/LIMITH = last_sent -/+ SOD_DELTA_COUNTS) wakes the CPU only when
 *   the signal moves by delta. Each wake sends a PKT_SOD with channel id, sequence number, node
 *   timestamp and value, then re-centres the window. If nothing is sent for SOD_HEARTBEAT_S a
 *   keyframe is sent so the receiver can resynchronize after lost packets.
 * ARM_SOD + COMMS_PERIODIC: conventional periodic transmission of every sample at SOD_FS in
 *   blocks of H01_PERIODIC_N — the comparator for send-on-delta at matched reconstruction error.
 * ARM_FLOOR: RTC running, everything else off (step K0 board floor).
 * UNTESTED ON HARDWARE.
 */
#include "config.h"
#if ARM == ARM_SOD || ARM == ARM_FLOOR
#include "hw.h"
#include "adc.h"
#include "node.h"
#include "radio.h"
#include "h01_protocol.h"

#if ARM == ARM_FLOOR
void arm_init(void) { }
void arm_poll(void) { }
#elif COMMS == COMMS_SOD
static volatile uint8_t limit_flag;
static int16_t last_sent;
static uint32_t t_last_send;

static void on_limit(void) { adc_lp_limit_irq(0, 0); limit_flag = 1; }

static void send_value(int16_t v, uint8_t flags)
{
    h01_sod_pkt_t p;
    p.h.type = PKT_SOD;
    p.h.node_id = NODE_ID;
    p.h.seq = next_seq();
    p.h.node_ticks = hw_now_ticks();
    p.channel = 0;
    p.flags = flags;
    p.value = v;
    radio_send(&p, sizeof p, p.h.seq, RADIO_MAX_RETRIES + 1u);
    last_sent = v;
    t_last_send = p.h.node_ticks;
    h01_runlog.sod_sent++;
    if (flags & 1u) h01_runlog.sod_keyframes++;
    h01_runlog.tx_attempts = radio_tx_attempts;
    h01_runlog.tx_failures = radio_tx_failures;
    h01_runlog.tx_bytes_ota = radio_tx_bytes_ota;
}

static void rearm(void)
{
    int32_t lo = last_sent - SOD_DELTA_COUNTS, hi = last_sent + SOD_DELTA_COUNTS;
    adc_lp_set_limits((int16_t)(lo < -32768 ? -32768 : lo), (int16_t)(hi > 32767 ? 32767 : hi));
    adc_lp_limit_irq(1, 1);
}

void arm_init(void)
{
    int16_t v = adc_single(AIN_S, 0);
    send_value(v, 3u);                         /* keyframe + first-after-restart */
    adc_lp_start(SOD_FS, (int16_t)(v - SOD_DELTA_COUNTS), (int16_t)(v + SOD_DELTA_COUNTS), on_limit, 0);
    adc_lp_limit_irq(1, 1);
    hw_timeout_set(SOD_HEARTBEAT_S * 32768u);
}

void arm_poll(void)
{
    if (limit_flag) {
        limit_flag = 0;
        adc_limit_low_flag = 0;
        send_value(adc_lp_last(), 0u);
        rearm();
        hw_timeout_set(SOD_HEARTBEAT_S * 32768u);
    } else if (hw_timeout_flag) {
        send_value(adc_lp_last(), 1u);         /* heartbeat keyframe */
        rearm();
        hw_timeout_set(SOD_HEARTBEAT_S * 32768u);
    }
}
#elif COMMS == COMMS_PERIODIC
#define NB 8u
static int16_t ring[H01_PERIODIC_N * NB] __attribute__((aligned(4)));
static volatile uint32_t blocks_done;
static uint32_t sent_blocks;
static volatile uint32_t t_block_end;
static void on_block(uint32_t i) { (void)i; t_block_end = hw_now_ticks(); blocks_done++; }

void arm_init(void) { adc_stream_start(SOD_FS, ring, H01_PERIODIC_N, NB, on_block); }

void arm_poll(void)
{
    while (sent_blocks < blocks_done) {
        uint32_t b = sent_blocks % NB;
        h01_periodic_pkt_t p;
        p.h.type = PKT_PERIODIC;
        p.h.node_id = NODE_ID;
        p.h.seq = next_seq();
        p.h.node_ticks = t_block_end - (H01_PERIODIC_N - 1u) * (32768u / SOD_FS);
        p.channel = 0;
        p.n = H01_PERIODIC_N;
        for (uint32_t k = 0; k < H01_PERIODIC_N; k++) p.v[k] = ring[b * H01_PERIODIC_N + k];
        radio_send(&p, sizeof p, p.h.seq, RADIO_MAX_RETRIES + 1u);
        sent_blocks++;
        h01_runlog.blocks++;
    }
    h01_runlog.tx_attempts = radio_tx_attempts;
    h01_runlog.tx_failures = radio_tx_failures;
    h01_runlog.tx_bytes_ota = radio_tx_bytes_ota;
}
#else
#error "ARM_SOD needs COMMS=COMMS_SOD or COMMS=COMMS_PERIODIC"
#endif
#endif
