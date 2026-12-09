"""Adversarial tests of the H01 one-to-one scoring policy (tools/h01/score.py).

SYNTHETIC CASES ONLY: hand-built schedules and detection times that stress the matching rules.
None of these numbers is a measurement or an H01 result.
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from h01 import score  # noqa: E402


def ev(eid, cls, onset, hold=0.2, rise=0.005, fall=0.005, delivered=True):
    if cls == "slow":
        rise, hold, fall = 2.0, 2.0, 0.5
    if cls == "nuisance":
        rise, hold, fall = 0.001, 0.003, 0.001
    return dict(event_id=eid, cls=cls, onset_s=onset, end_s=onset + rise + hold + fall, rise_s=rise,
                amp_uv=100_000, delivered=delivered)


def roles(r):
    return list(r["detection_roles"])


def test_old_defect_one_detection_cannot_credit_two_events():
    E = [ev(1, "nominal", 10.0), ev(2, "nominal", 10.5)]
    r = score.score(E, [10.6], 3600)
    assert r["by_class"]["nominal"]["k"] == 1                 # was 2 before the audit
    assert r["per_event"][1]["detected"] and not r["per_event"][0]["detected"]  # nearest anchor
    assert r["n_ambiguous_detections"] == 1


def test_two_detections_two_overlapping_events_both_credited():
    E = [ev(1, "nominal", 10.0), ev(2, "nominal", 10.4)]
    r = score.score(E, [10.38, 11.5], 3600)
    assert r["by_class"]["nominal"]["k"] == 2 and r["false_alarms"] == 0 and r["duplicates"] == 0
    assert not any(p["timely"] for p in r["per_event"])       # credited but late
    # the sensitivity policy loses one of them here, and the difference is reported
    g = score.score(E, [10.38, 11.5], 3600, policy="causal_greedy", compare_policy=None)
    assert g["by_class"]["nominal"]["k"] == 1 and g["duplicates"] == 1
    assert r["items_outcome_differs_under_causal_greedy"] == 1


def test_multiple_detections_one_event_are_duplicates_not_false_alarms():
    r = score.score([ev(1, "strong", 5.0, hold=0.4)], [5.03, 5.2, 5.9, 6.3], 3600)
    assert roles(r) == ["hit", "duplicate", "duplicate", "duplicate"]
    assert r["false_alarms"] == 0 and r["duplicates"] == 3


def test_nuisance_true_event_conflict():
    E = [ev(1, "nuisance", 20.0), ev(2, "strong", 20.3)]
    r = score.score(E, [20.31], 3600)                         # eligible for both: nearer anchor wins
    assert r["by_class"]["strong"]["k"] == 1 and r["by_class"]["nuisance"]["k"] == 0
    r = score.score(E, [20.02, 20.31], 3600)
    assert roles(r) == ["nuisance_acceptance", "hit"]
    r = score.score(E, [20.02], 3600)                         # before the strong event's window
    assert r["by_class"]["nuisance"]["acceptance"] == 1 and r["by_class"]["strong"]["k"] == 0


def test_nuisance_detected_once_and_repeated():
    r = score.score([ev(1, "nuisance", 3.0)], [3.02, 3.3], 3600)
    assert roles(r) == ["nuisance_acceptance", "nuisance_duplicate"]
    assert r["false_alarms"] == 0 and r["nuisance_duplicates"] == 1


def test_deadline_applies_to_credited_detection_only():
    r = score.score([ev(1, "nominal", 5.0)], [5.5], 3600)
    p = r["per_event"][0]
    assert p["detected"] and not p["timely"]
    assert p["recognition_latency_s"] == pytest.approx(0.5)
    r = score.score([ev(1, "slow", 5.0)], [6.9], 3600)        # anchor = 6.0 (half amplitude)
    p = r["per_event"][0]
    assert p["timely"] and p["latency_from_deadline_reference_s"] == pytest.approx(0.9)
    assert p["recognition_latency_s"] == pytest.approx(1.9)


def test_burst_members_and_gap_false_alarm():
    E = [ev(i + 1, "burst_member", 30.0 + 1.0 * i, hold=0.2) for i in range(4)]
    det = [30.03, 31.03, 32.03, 33.03, 33.75]                 # last is outside member-4 window (33.51)
    r = score.score(E, det, 3600)
    assert r["by_class"]["burst_member"]["k"] == 4 and r["false_alarms"] == 1


def test_one_detection_inside_burst_credits_one_member_only():
    E = [ev(1, "burst_member", 30.0, hold=0.2), ev(2, "burst_member", 30.5, hold=0.2)]
    r = score.score(E, [30.48], 3600)                         # windows overlap; one detection
    assert r["by_class"]["burst_member"]["k"] == 1


def test_undelivered_event_excluded_not_false_alarm():
    E = [ev(1, "nominal", 5.0, delivered=False), ev(2, "nominal", 9.0)]
    r = score.score(E, [5.03, 9.02], 3600)
    assert roles(r) == ["excluded", "hit"]
    assert r["false_alarms"] == 0 and r["by_class"]["nominal"]["n"] == 1


def test_recognition_latency_is_separate_from_onset_estimation():
    E = [ev(1, "nominal", 10.0)]
    r = score.score(E, [10.050], 3600)
    rep = [dict(t_trigger_s=10.030, onset_offset_ms=25, baseline=1707, amplitude=341, slow=0,
                precursor=0, flags=0x21)]
    c = score.characterization_errors(E, r, rep, counts_per_mV=1 / 0.293)
    assert r["per_event"][0]["recognition_latency_s"] == pytest.approx(0.050)
    assert c[0]["onset_estimation_err_ms"] == pytest.approx(5.0)
    assert abs(c[0]["baseline_err_mV"]) < 1.0 and abs(c[0]["amplitude_err_pct"]) < 1.0


def test_characterization_only_on_hits_and_unknown_baseline_flagged():
    E = [ev(1, "nominal", 10.0), ev(2, "nominal", 20.0)]
    r = score.score(E, [10.05, 15.0, 20.05], 3600)            # middle detection is a false alarm
    reps = [dict(t_trigger_s=t, onset_offset_ms=20, baseline=0, amplitude=341, slow=0, precursor=0,
                 flags=0x10) for t in (10.03, 15.0, 20.03)]
    c = score.characterization_errors(E, r, reps, counts_per_mV=1 / 0.293)
    assert [x["event_id"] for x in c] == [1, 2]
    s = score.characterization_summary(c)
    assert s["baseline_unknown_fraction"] == 1.0 and math.isnan(s["baseline_within_tol"])


@pytest.mark.parametrize("seed", range(25))
def test_randomized_invariants_and_maximum_matching(seed):
    rng = np.random.default_rng(seed)
    classes = ["strong", "nominal", "weak", "burst_member", "nuisance", "slow"]
    E, t = [], 0.0
    for i in range(30):
        t += rng.uniform(0.05, 1.5)                           # deliberately dense: windows overlap
        E.append(ev(i + 1, classes[rng.integers(len(classes))], t,
                    delivered=bool(rng.random() > 0.1)))
    det = np.sort(rng.uniform(0, t + 3, rng.integers(5, 60)))
    for pol in ("optimal", "causal_greedy"):
        m = score.match(E, det, pol)
        credited = m["item_det"][m["item_det"] >= 0]
        assert len(set(credited)) == len(credited)            # no detection credited twice
        assert all(m["det_item"][d] == i for i, d in enumerate(m["item_det"]) if d >= 0)
        r = score.score(E, det, 3600, policy=pol, compare_policy=None)
        assert len(r["detection_roles"]) == len(det)
        n_credit = sum(x in ("hit", "nuisance_acceptance", "excluded") and
                       m["item_det"][m["det_item"][k]] == k for k, x in enumerate(r["detection_roles"]))
        assert n_credit == len(credited)
    # the optimal policy achieves the maximum bipartite matching cardinality
    elig = score._eligibility(E, det)
    mm = maximum_bipartite_matching(csr_matrix(elig.astype(int)), perm_type="column")
    assert np.sum(score.match(E, det, "optimal")["item_det"] >= 0) == np.sum(mm >= 0)
