"""H01 analysis and fixture tools (Project ABYSS hardware experiment H01).

Modules
-------
stimulus   schedule generation, bit-exact mirror of firmware/common/stim_synth.c, fixture header
cbuild     compiles firmware/common/*.c for the host (used by stimulus and the tests)
fixture_log parser for the fixture's binary UART log
align      timebase alignment (fixture microseconds, meter seconds, node RTC ticks)
score      detection / latency / characterization scoring against independent ground truth
energy     meter-trace integration, calibration correction, segment allocation
sod        send-on-delta and periodic reconstruction, loss and resynchronization metrics
calib      power-meter calibration from known loads
readout    decoder for the node's retained run log (read by debugger after a run)

Nothing in this package contains or produces measurements by itself. Tests use synthetic data
that is labelled as such and must never be reported as results.
"""
__version__ = "0.1.0"
