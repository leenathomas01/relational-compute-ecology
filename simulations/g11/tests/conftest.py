import copy
import sys
from pathlib import Path

import pytest

G11 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G11))
sys.path.insert(0, str(G11.parent))

from mech.common import Network, g1_tuned, load  # noqa: E402


@pytest.fixture(scope="session")
def cfg():
    c = load()
    c["time"]["duration"] = 6.0
    c["time"]["burn_in"] = 1.0
    c["events"]["start"] = 0.5
    c["events"]["min_gap"] = 0.8
    c["disturbance"]["switch_window"] = [0.45, 0.55]
    c["splits"]["dev_rounds"] = 1
    return c


@pytest.fixture(scope="session")
def net(cfg):
    return Network(cfg)


@pytest.fixture(scope="session")
def tuned():
    return copy.deepcopy(g1_tuned())
