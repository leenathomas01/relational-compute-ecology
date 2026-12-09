/*
 * H01 node pin map for the nRF52840 DK (PCA10056). Verify every pin against the schematic of
 * YOUR board revision before wiring: pins below were chosen to avoid the DK's UART (P0.05-P0.08),
 * QSPI flash (P0.17-P0.23), buttons and LEDs, but the authoring environment had no board to check.
 * Any free analog input works for S/TR1/TR2; any free GPIO works for the markers.
 */
#ifndef H01_BOARD_H
#define H01_BOARD_H

/* Analog inputs (SAADC PSELP values: AnalogInput0 = AIN0 = P0.02, AIN1 = P0.03, AIN2 = P0.04) */
#define AIN_S          1u   /* SAADC_CH_PSELP_PSELP_AnalogInput0: shared sensor node S */
#define AIN_TR1        2u   /* AnalogInput1: arm-C analog trace, tau ~1 s */
#define AIN_TR2        3u   /* AnalogInput2: arm-C analog trace, tau ~5 s */

/* Port 1 GPIOs (Arduino header D0-D7 on the DK map to P1.01-P1.08) */
#define PIN_MK_DET     1u   /* marker: detection decision (30 us pulse)          -> meter logic D0 */
#define PIN_MK_WAKE    2u   /* marker: CPU awake (high while not in WFE)         -> meter logic D1 */
#define PIN_MK_RADIO   3u   /* marker: radio active                              -> meter logic D2 */
#define PIN_MK_ADC     4u   /* marker: dense capture / candidate sampling active -> meter logic D3 */
#define PIN_C_WAKE     5u   /* input: arm-C persistence comparator output (SENSE high) */
#define PIN_C_CLR      6u   /* output (open-drain style, normally input): discharge persistence node */
#define PIN_MK_CLOCK   7u   /* marker: node RTC clock mark (toggles every 10 s, PPI) -> meter logic D4 */
/* ARM_B_LPCOMP: S is also wired to AIN4 (P0.28) so that LPCOMP and SAADC never share a pin. */

#endif
