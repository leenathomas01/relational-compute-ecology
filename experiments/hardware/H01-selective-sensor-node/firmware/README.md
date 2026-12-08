# H01 firmware — prototype, compiled, never run on hardware

**Status (2026-12-08).** Every image listed below was compiled with `-Wall -Wextra -Werror` by
arm-none-eabi-gcc 13.2.1 against Nordic's nrfx MDK headers (GitHub `NordicSemiconductor/nrfx`,
cloned 2026-12-08) and CMSIS 5 core headers. **None has been flashed or run.** Register-level code
written without a board to test on will have bring-up bugs; the characterization steps K0–K6
(`../docs/POWER_MEASUREMENT.md`) are designed to expose them before any comparison run. Treat this
as a starting point for a builder, not as a validated implementation.

The portable modules in `common/` are compiled for the host by the test suite and are checked
there: the stimulus synthesizer is bit-exact against an independent Python implementation, the
detector agrees with the behavioral-simulation rule, and the feature code recovers synthetic
events (`../tests/test_tools.py`).

## Layout

| Path | Contents |
| --- | --- |
| `common/stim_synth.[ch]` | Deterministic stimulus synthesizer (fixture; mirrored in `tools/h01/stimulus.py`) |
| `common/detector.[ch]` | Digital detector rule for arms A/B (fixed point): EWMA baseline, threshold with hysteresis, first-order persistence, refractory; optional event-protected baseline |
| `common/evfeat.[ch]` | Downstream event characterization, identical in every arm; records which pre-trigger history was used |
| `common/h01_protocol.h` | Radio packet formats (event report, send-on-delta, periodic, heartbeat, ACK) |
| `node/src/` | Node application: `hw.c` (clocks, RTC timebase, markers, RAM power, DK flash power-down), `adc.c` (SAADC stream / low-power single-sample / capture / single), `radio.c` (ACKed link), `arm_a.c`, `arm_b.c`, `arm_c.c`, `arm_sod.c` (send-on-delta, periodic, floor) |
| `node/Makefile` | One image per arm/variant (`make matrix` builds all) |
| `fixture/src/main.c` | Fixture: PWM stimulus, reference DAQ, coded sync pulses, radio receiver with loss injection, binary UART log |
| `mk/` | Shared make rules; node linker script confining RAM to 64 kB so RAM8 can be powered off |

## Build

```bash
sudo apt-get install gcc-arm-none-eabi libnewlib-arm-none-eabi make
git clone --depth 1 https://github.com/NordicSemiconductor/nrfx.git ~/ext/nrfx
git clone --depth 1 --filter=blob:none --sparse https://github.com/ARM-software/CMSIS_5.git ~/ext/cmsis
(cd ~/ext/cmsis && git sparse-checkout set CMSIS/Core/Include)
cd node && make matrix NRFX_DIR=~/ext/nrfx CMSIS_DIR=~/ext/cmsis
cd ../fixture && make NRFX_DIR=~/ext/nrfx CMSIS_DIR=~/ext/cmsis   # after generating schedule_gen.h
```

Each image is written with a `.sha256` file; the hash goes into the run manifest. The nrfx MDK
revision used must be recorded (`git -C ~/ext/nrfx rev-parse HEAD`).

## Images built on 2026-12-08 (text / data / bss bytes)

| image | text | data | bss |
| --- | --- | --- | --- |
| ARM_FLOOR (DK flash deep power-down on / off) | 2804 / 2712 | 72 | 9832 |
| ARM_A, no radio / event reports | 7060 / 7960 | 152 | 41676 / 41756 |
| ARM_B_LP at 1024, 512, 256, 128 Hz | ≈ 7864 | 152 | 10948 |
| ARM_B_LP, event-protected baseline variant | 7868 | 152 | 10948 |
| ARM_B_LP, event reports | 8772 | 152 | 11036 |
| ARM_B_RING at 1024, 512, 256, 128 Hz | ≈ 7372 | 152 | 41668 / 26308 / 18628 / 14788 |
| ARM_C history none / analog trace / digital ring | 5656 / 5776 / 6000 | 72 | 10868 / 10872 / 18552 |
| ARM_C trace, event reports | 6680 | 72 | 10956 |
| ARM_SOD send-on-delta / periodic | 4592 / 4140 | 72 | 9924 / 10056 |
| fixture (placeholder schedule) | 5708 | 72 | 19044 |

## Bugs found while compiling (fixed before commit)

* Arm C's history selection compared against a C `enum` inside `#if`; the preprocessor evaluates
  unknown identifiers as 0, so the digital-ring variant silently compiled as the no-history variant.
  Found because the two images had identical sizes. Now uses preprocessor constants with a
  `_Static_assert` tying them to the enum.
* `features.h` shadowed glibc's `<features.h>` in host builds; renamed `evfeat.h`.
* The sync-pulse anchor (one long pulse per minute) could not resolve which minute a late-started
  meter recording began in; the pulse widths now encode the absolute pulse index.

## Known limitations of the prototype

* Pin assignments (`node/src/board.h`, `fixture/src/main.c`) and the DK flash pins are unverified
  against a physical board.
* The radio waits by polling with the CPU awake. That is the implementation measured, identically in
  every arm; a lower-energy radio implementation is a possible later variant, not part of H01.
* Arm B-ring and C-ring pause the digital ring during the 0.5 s post-trigger capture; schedules keep
  events ≥ 0.8 s apart so that no arm is structurally blind, and the gap is logged.
* B-adc-lp updates its baseline from one sample per second (sparse EWMA), which adds baseline noise
  that the continuous analog high-pass does not have. That is a property of the design being tested.
* The SAADC's current between samples in each mode, the charge per isolated conversion, and the
  wake overhead are not known from any datasheet; steps K2–K4 measure them.
