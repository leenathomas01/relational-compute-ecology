/* H01 minimal proprietary-radio link — see radio.h. Register-level, nRF52840.
 * Prototype: waits by polling (CPU awake). A lower-energy variant would use SHORTS plus WFE;
 * the measured cost of this implementation is what the comparison uses, and the radio code is
 * identical in every arm. UNTESTED ON HARDWARE. */
#include "radio.h"
#include "hw.h"
#include "config.h"
#include "h01_protocol.h"
#include <string.h>

uint32_t radio_tx_attempts, radio_tx_failures, radio_tx_bytes_ota;
static uint8_t txbuf[1 + H01_MAX_PAYLOAD];
static uint8_t rxbuf[1 + H01_MAX_PAYLOAD];

void radio_init(void)
{
    NRF_RADIO->POWER = 1;
    NRF_RADIO->MODE = RADIO_MODE_MODE_Nrf_1Mbit << RADIO_MODE_MODE_Pos;
    NRF_RADIO->TXPOWER = RADIO_TXPOWER_TXPOWER_0dBm << RADIO_TXPOWER_TXPOWER_Pos;
    NRF_RADIO->FREQUENCY = H01_RADIO_FREQ_MHZ_OFFSET;
    NRF_RADIO->PCNF0 = (8u << RADIO_PCNF0_LFLEN_Pos);
    NRF_RADIO->PCNF1 = (H01_MAX_PAYLOAD << RADIO_PCNF1_MAXLEN_Pos) |
                       (4u << RADIO_PCNF1_BALEN_Pos) |
                       (RADIO_PCNF1_ENDIAN_Little << RADIO_PCNF1_ENDIAN_Pos) |
                       (RADIO_PCNF1_WHITEEN_Enabled << RADIO_PCNF1_WHITEEN_Pos);
    NRF_RADIO->BASE0 = H01_RADIO_BASE0;
    NRF_RADIO->PREFIX0 = H01_RADIO_PREFIX0;
    NRF_RADIO->TXADDRESS = 0;
    NRF_RADIO->RXADDRESSES = 1;
    NRF_RADIO->CRCCNF = RADIO_CRCCNF_LEN_Two << RADIO_CRCCNF_LEN_Pos;
    NRF_RADIO->CRCPOLY = 0x11021u;
    NRF_RADIO->CRCINIT = 0xFFFFu;
    NRF_RADIO->DATAWHITEIV = 0x40u | 0x25u;
    NRF_RADIO->SHORTS = RADIO_SHORTS_READY_START_Msk | RADIO_SHORTS_END_DISABLE_Msk;
}

static void wait_disabled(void)
{
    while (!NRF_RADIO->EVENTS_DISABLED) { }
    NRF_RADIO->EVENTS_DISABLED = 0;
}

static int wait_ack(uint16_t seq)
{
    NRF_RADIO->PACKETPTR = (uint32_t)rxbuf;
    NRF_RADIO->EVENTS_DISABLED = 0;
    NRF_RADIO->EVENTS_END = 0;
    NRF_RADIO->TASKS_RXEN = 1;
    uint32_t t0 = hw_now_ticks();
    while (!NRF_RADIO->EVENTS_END) {
        if (hw_now_ticks() - t0 > RADIO_ACK_TIMEOUT_TICKS) {
            NRF_RADIO->TASKS_DISABLE = 1;
            wait_disabled();
            return 0;
        }
    }
    wait_disabled();
    if (!NRF_RADIO->CRCSTATUS || rxbuf[0] < sizeof(h01_ack_pkt_t)) return 0;
    const h01_ack_pkt_t *a = (const h01_ack_pkt_t *)&rxbuf[1];
    return (a->type & PKT_ACK) && a->node_id == NODE_ID && a->seq == seq;
}

uint32_t radio_send(const void *payload, uint8_t len, uint16_t seq, uint32_t max_attempts)
{
    if (len > H01_MAX_PAYLOAD) return 0;
    mk_set(PIN_MK_RADIO);
    hw_hfclk_start();
    txbuf[0] = len;
    memcpy(&txbuf[1], payload, len);
    uint32_t ok = 0, k;
    for (k = 1; k <= max_attempts && !ok; k++) {
        radio_tx_attempts++;
        radio_tx_bytes_ota += (uint32_t)len + H01_OTA_OVERHEAD_BYTES;
        NRF_RADIO->PACKETPTR = (uint32_t)txbuf;
        NRF_RADIO->EVENTS_DISABLED = 0;
        NRF_RADIO->TASKS_TXEN = 1;
        wait_disabled();
        ok = (uint32_t)wait_ack(seq);
    }
    hw_hfclk_stop();
    mk_clr(PIN_MK_RADIO);
    if (!ok) { radio_tx_failures++; return 0; }
    return k - 1;
}
