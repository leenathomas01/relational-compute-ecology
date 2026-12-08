"""Deterministic seed scheme.

Every exogenous random stream is drawn from
``SeedSequence(base_seed, spawn_key=(split_id, episode_index, component_id))``.

* Splits (dev / tune / eval / ...) use different ``split_id`` values, so their
  sequences are disjoint by construction.
* Within a split, all stages with the same ``episode_index`` share the same
  base disturbance, observation noise, event times and dither, so stage
  variants (e.g. ``3_cue`` vs ``3_no_cue``) are matched controls and arms are
  compared on identical sequences (paired design).
* Each signal component has its own stream, so enabling one component never
  changes the random draws of another.
"""

from __future__ import annotations

import numpy as np

SPLIT_IDS = {"dev": 1, "tune": 2, "eval": 3, "convergence": 4, "test": 9}

COMPONENTS = {
    "base": 0,
    "events": 1,
    "cue_noise": 2,
    "obs_noise": 3,
    "dither": 4,
    "switch": 5,
    "shuffle": 6,
    "event_types": 7,
}


def component_rng(base_seed: int, split: str, idx: int, component: str) -> np.random.Generator:
    ss = np.random.SeedSequence(base_seed, spawn_key=(SPLIT_IDS[split], int(idx), COMPONENTS[component]))
    return np.random.default_rng(ss)
