# Bill of materials and datasheet register

The machine-readable BOM is [`bom.csv`](bom.csv) (group, reference, quantity, function, candidate
part, alternatives, key requirement, energy boundary, datasheet-register id). The datasheet
register is [`datasheet_register.csv`](datasheet_register.csv). Prices are deliberately omitted:
none were verified.

## Scope

* **Node** (inside the energy boundary): one nRF52840 DK, one S-board (photodiode, LPV811 buffer,
  two-pole filter), one C-board (two TLV3691 comparators, dividers, persistence RC, two analog
  traces, jumpers). Roughly 35 passive parts and 3 ICs beyond the DK.
* **Fixture** (outside the boundary): a second nRF52840 DK, an LED driver, a reference photodiode,
  an enclosure and a diffuser.
* **Instruments**: a power meter with synchronous digital inputs, a calibration DMM and loads, an
  oscilloscope for characterization only.

Everything is through-hole or 0805/1206/SOT-23/SC70 and can be hand-soldered. A university lab will
usually already have the DMM, oscilloscope and a bench supply.

## Datasheet register (summary)

Values were read from vendor pages on 2026-12-08 unless marked otherwise. **Typical** values are
not guarantees; the energy estimate uses them only as a prior.

| Part | Parameter used | Value | Source status |
| --- | --- | --- | --- |
| nRF52840 | System ON idle + RTC, no RAM / full RAM retention | 1.50 / 3.16 µA typ | PS, verified |
| nRF52840 | System ON idle, wake on GPIOTE PORT / GPIOTE IN | 2.36 / 17.37 µA typ (full RAM) | PS, verified |
| nRF52840 | SAADC running 16 ksps, TACQ 20 µs, HFXO, DC/DC | 1.24 mA typ | PS, verified |
| nRF52840 | Charge per isolated SAADC conversion from idle | **not specified** | measure (K2) |
| nRF52840 | EasyDMA current between samples, buffer > 1 | **not quantified** (vendor example warns) | measure (K3) |
| nRF52840 | Radio TX 0 dBm / RX, 1 Mbps, DC/DC | 6.40 / 6.26 mA typ | PS, verified |
| nRF52840 | CPU 64 MHz from flash, DC/DC | 3.3 mA typ | PS, verified |
| nRF52840 | COMP low-power mode | 30.1 µA typ | PS, verified |
| nRF52840 | LPCOMP extra current in System ON | ≈ 17 µA | vendor forum, not datasheet |
| nRF52833 (assumed same on 52840) | SAADC TACQ vs max source resistance | 3 µs ≤ 10 kΩ … 40 µs ≤ 800 kΩ | PS, verified for 52833 |
| nRF52840 | Errata 241/276: 400–450 µA static after disabling a multi-channel/burst SAADC | — | errata, verified; firmware uses one channel at a time |
| TLV3691 | Iq; propagation delay; offset; hysteresis | 75 nA typ, 150 nA max; 24 µs; 15 mV max; ±17 mV | TI, verified |
| TLV7032 (alternative) | Iq; delay; offset | 315 nA (headline); 3 µs; 8 mV max | TI, headline verified |
| LPV811 | Iq; GBW; offset | 450 nA typ, 540 nA max at 3.3 V; 8 kHz; 370 µV max | TI, verified |
| BPW34 | C_D; dark current | 70 pF @0 V, 25/40 pF @3 V; 2/30 nA @10 V | Vishay, verified via datasheet copies |
| PPK2 | ranges, resolution, accuracy, rate | R1 200 nA–50 µA at 0.2 µA; ±10 % avg, ±2 % offset; 100 kS/s | Nordic UG, verified |
| Joulescope JS220 | rate, bandwidth, resolution | 2 MS/s, 300 kHz, 0.5 nA | distributor pages; accuracy table not read |
| nRF52840 DK | current-measurement setup | cut SB40, P22 in series; no USB power; no serial terminal | Nordic UG, verified; other parts on the measured domain **not** confirmed |

Not verified at all (must be measured or looked up by the builder): nRF52840 pin leakage, LED and
driver parts, BAS416 leakage, film-capacitor leakage, the DK's board overhead on the measured rail,
HFXO/HFINT start-up charge, and every timing figure for the radio exchange.
