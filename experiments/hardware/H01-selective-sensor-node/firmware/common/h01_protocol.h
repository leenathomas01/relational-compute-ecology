/*
 * H01 radio packet formats (Nordic proprietary 1 Mbit/s, 4-byte address, 16-bit CRC).
 * All multi-byte fields little-endian. Over-the-air frame = preamble(1) + address(4) +
 * LENGTH(1) + payload(len) + CRC(2); the analysis counts all of it as transmitted bits and
 * reports payload fraction (G1B found headers, timestamps and identifiers were 70-83 % of
 * transmitted values; H01 measures the physical equivalent).
 * UNTESTED ON HARDWARE.
 */
#ifndef H01_PROTOCOL_H
#define H01_PROTOCOL_H
#include <stdint.h>

#define H01_RADIO_FREQ_MHZ_OFFSET 80u        /* 2480 MHz; above most Wi-Fi channels */
#define H01_RADIO_BASE0          0xC2A5E1B7u
#define H01_RADIO_PREFIX0        0x5Bu
#define H01_MAX_PAYLOAD          32u
#define H01_OTA_OVERHEAD_BYTES   8u          /* preamble + address + length + CRC */

enum { PKT_EVENT = 1, PKT_SOD = 2, PKT_PERIODIC = 3, PKT_HEARTBEAT = 4, PKT_ACK = 0x80 };

/* Common header: 8 bytes */
typedef struct __attribute__((packed)) {
    uint8_t  type;
    uint8_t  node_id;
    uint16_t seq;            /* per-node, wraps; receiver detects gaps */
    uint32_t node_ticks;     /* node RTC1 ticks (32768 Hz) extended to 32 bits */
} h01_hdr_t;

/* Event report: header + 14 bytes = 22-byte payload */
typedef struct __attribute__((packed)) {
    h01_hdr_t h;
    uint8_t  channel;        /* sensor channel id (0 in the single-channel design) */
    uint8_t  hist_flags;     /* hist_t in low nibble, FEAT_* flags >> 4 in high nibble */
    int16_t  baseline;       /* ADC counts */
    int16_t  amplitude;      /* ADC counts */
    int16_t  onset_offset_ms;
    uint16_t rise_ms;
    uint16_t duration_ms;
    int16_t  precursor;      /* ADC counts */
} h01_event_pkt_t;

/* Send-on-delta value: header + 4 bytes = 12-byte payload */
typedef struct __attribute__((packed)) {
    h01_hdr_t h;
    uint8_t  channel;
    uint8_t  flags;          /* bit0 keyframe (heartbeat/resync), bit1 first after restart */
    int16_t  value;          /* ADC counts of the sample that crossed +/- delta */
} h01_sod_pkt_t;

/* Periodic block: header + 2 + 2*N values (N <= 11) */
#define H01_PERIODIC_N 8u
typedef struct __attribute__((packed)) {
    h01_hdr_t h;
    uint8_t  channel;
    uint8_t  n;
    int16_t  v[H01_PERIODIC_N];   /* consecutive samples at the periodic rate, first at node_ticks */
} h01_periodic_pkt_t;

/* Heartbeat: header + counters (16 bytes total payload) */
typedef struct __attribute__((packed)) {
    h01_hdr_t h;
    uint16_t wakes;
    uint16_t detections;
    uint16_t tx_attempts;
    uint16_t tx_failures;
} h01_heartbeat_pkt_t;

/* Acknowledgement from the receiver: 4 bytes */
typedef struct __attribute__((packed)) {
    uint8_t  type;           /* PKT_ACK | acked type */
    uint8_t  node_id;
    uint16_t seq;
} h01_ack_pkt_t;

#endif
