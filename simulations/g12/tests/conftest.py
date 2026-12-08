import sys
from pathlib import Path

import pytest

G12 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G12))
sys.path.insert(0, str(G12.parent))
sys.path.insert(0, str(G12.parent / "g11"))

from m12.common import load  # noqa: E402
from m12.features import networks  # noqa: E402


@pytest.fixture(scope="session")
def cfg():
    c = load()
    c["time"]["duration"] = 6.0
    c["time"]["burn_in"] = 1.0
    c["events"]["start"] = 0.5
    c["disturbance"]["switch_window"] = [0.45, 0.55]
    return c


@pytest.fixture(scope="session")
def net(cfg):
    return networks(cfg)[7]
