"""Resource ledger with an explicit system boundary.

FRONT END (sensor node): ADC conversions, comparator evaluations, continuously evolving state updates
(filters/baselines kept at the sensor, whether imagined as analog or digital: never free), buffers.
LINK: communication events and transmitted payload (values, not events).
DOWNSTREAM: feature updates, processor activations (scorer evaluations), active-node time,
persistent and temporary storage.
OVERHEAD (either side, listed separately): monitoring (baseline/noise-floor tracking), gating,
learning, recruitment bookkeeping.

All entries are modeled operation or value counts. None of them is energy.
"""

from __future__ import annotations

FIELDS = (
    "fe_adc", "fe_compare", "fe_state", "fe_buffer_peak",
    "comm_events", "payload",
    "ds_feature_updates", "ds_scorer_evals", "ds_macs", "ds_active_samples", "ds_storage_persistent", "ds_storage_temp_peak",
    "ov_monitor", "ov_gate", "ov_learn", "ov_recruit",
)
PEAK = {"fe_buffer_peak", "ds_storage_persistent", "ds_storage_temp_peak"}


class Ledger(dict):
    def __init__(self, **kw):
        super().__init__({f: 0.0 for f in FIELDS})
        for k, v in kw.items():
            self.add(k, v)

    def add(self, k, v):
        if k not in FIELDS:
            raise KeyError(k)
        if k in PEAK:
            self[k] = max(self[k], float(v))
        else:
            self[k] += float(v)
        return self

    def merge(self, other):
        for k in FIELDS:
            self.add(k, other[k])
        return self

    def per_hour(self, hours):
        return {k: (v if k in PEAK else v / hours) for k, v in self.items()}

    @property
    def downstream_ops(self):
        return self["ds_feature_updates"] + self["ds_macs"]

    @property
    def frontend_ops(self):
        return self["fe_adc"] + self["fe_compare"] + self["fe_state"]


def total(ledgers):
    L = Ledger()
    for x in ledgers:
        L.merge(x)
    return L
