/* H01 minimal proprietary-radio link with acknowledgement and retries. UNTESTED ON HARDWARE. */
#ifndef H01_RADIO_H
#define H01_RADIO_H
#include <stdint.h>

void radio_init(void);
/* Sends len bytes (<= 32) and waits for an ACK with the same seq. Returns the number of
 * attempts used (1..max) on success, or 0 if every attempt failed. HFXO is started and stopped
 * around the exchange; all of it is inside the measured energy. */
uint32_t radio_send(const void *payload, uint8_t len, uint16_t seq, uint32_t max_attempts);

extern uint32_t radio_tx_attempts, radio_tx_failures, radio_tx_bytes_ota;

#endif
