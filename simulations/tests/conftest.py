import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rce_sim.config import load_config  # noqa: E402
from rce_sim.reservoir import Network  # noqa: E402


@pytest.fixture(scope="session")
def cfg():
    return load_config(ROOT / "configs" / "smoke.toml")


@pytest.fixture(scope="session")
def default_cfg():
    return load_config(ROOT / "configs" / "default.toml")


@pytest.fixture(scope="session")
def net(cfg):
    return Network(cfg)
