"""Resource ledger for G1B (modeled counts only; nothing here is energy).

COMMUNICATION  tx (transmissions, one per hop or per broadcast), rx (receptions), payload (values carried,
               counted per transmission), meta (header values per transmission: source id, observation
               timestamp, channel/type id; +2 for floods: sequence, TTL; +1 for routed unicast: destination;
               + one channel id per value when the continuous collector concatenates values).
               tx is split by purpose: data, adapt (exploration, subscription, survey, planning), alarm.
PROCESSING     fe (continuously active front-end updates at nodes: transient, level, context state; or at the
               sink for the continuous collector), score (score evaluations by deciders), learn (structure-
               learning counter updates), adapt (link-table bookkeeping).
STORAGE        store_peak (values held at the busiest unit), store_total (values held network-wide, peak),
               learned (learned-state values: counters and link tables).
"""

from __future__ import annotations

FIELDS = ("tx_data", "tx_adapt", "tx_alarm", "rx", "payload", "meta", "msgs",
          "fe", "score", "learn", "adapt", "store_peak", "store_total", "learned",
          "links_formed", "links_dropped")
PEAK = {"store_peak", "store_total", "learned"}


class Ledger(dict):
    def __init__(self, **kw):
        super().__init__({f: 0.0 for f in FIELDS})
        for k, v in kw.items():
            self.add(k, v)

    def add(self, k, v):
        if k not in FIELDS:
            raise KeyError(k)
        self[k] = max(self[k], float(v)) if k in PEAK else self[k] + float(v)
        return self

    def merge(self, o):
        for k in FIELDS:
            self.add(k, o[k])
        return self

    @property
    def tx(self):
        return self["tx_data"] + self["tx_adapt"] + self["tx_alarm"]

    @property
    def values(self):
        return self["payload"] + self["meta"]


def total(ls):
    L = Ledger()
    for x in ls:
        L.merge(x)
    return L
