# Low-voltage safety limits

H01 is a low-voltage, low-power bench experiment. Nobody needs to open, modify or wire anything
connected to mains.

| Item | Limit |
| --- | --- |
| Any voltage in the node, fixture or instruments' outputs | ≤ 5.5 V DC (node 3.0 V; fixture 3.3/5 V from USB) |
| Node supply current limit (meter source mode) | set ≤ 50 mA (normal peak ≈ 15 mA during radio) |
| Fixture LED drive | ≤ 22 mA by design (150 Ω sense, 3.3 V full scale); 50 mA polyfuse in the 5 V feed |
| Power sources | certified USB power supply or computer USB port; certified bench supply only if its output is limited to ≤ 6 V and ≤ 0.5 A |
| Batteries | not used in the main protocol. Lithium cells of any kind are excluded. The optional capacitor cross-check uses a capacitor rated ≥ 1.5 × its working voltage with a bleed resistor across it |
| Radio | 2.4 GHz, 0 dBm, using the development kits as supplied. Check local regulations for unlicensed ISM operation; do not raise TX power |
| Optical | IR LED at ≤ 22 mA inside a closed box behind a diffuser; do not look into the LED with the box open (IR is invisible and the blink reflex does not protect against it); no lasers |
| Temperature | no component above 60 °C (none should exceed a few degrees above ambient) |
| ESD | grounded mat and wrist strap when handling the high-impedance C-board |
| Soldering | ventilation / fume extraction; leaded solder hygiene if used; IPA for board cleaning in a ventilated area away from ignition sources |

Interlocks: none are needed at these energies. Hard limits are hardware (current limit, polyfuse,
sense resistor), never firmware. Disconnect all power before re-wiring jumpers.

Out of scope: anything above 5.5 V, mains-powered custom circuits, high-power LEDs, lasers, and any
connection to shared or live infrastructure.
