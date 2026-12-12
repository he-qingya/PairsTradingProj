"""The config and the Phase IV model were frozen on 12 Dec 2026 after CP4 (Rule 7).

If this test fails, someone changed a frozen number or the saved trade filter.
Undo the change. Only Lincoln can unfreeze, and the diary must say why.
Values are compared after parsing, so Windows line endings do not matter.
"""
import hashlib
import json

from common.config import REPO_ROOT, load_config

FROZEN_CONFIG_SHA256 = "f2b6eeb705c6817e8611b0317d6a2766bf6381775c4762927c4a6553357da8ae"
FROZEN_THRESHOLD = "ca048e090cf16acf10332c506a7ba992c36fe543ad56ae64b9616ab960f4caa4"
FROZEN_FEATURES = "bfcee93c3663bb4a094faffe1a828b41e0b05af0fd2382639dcb3ee5bd5a8063"
FROZEN_MODEL_SHA256 = "d431481644978110888c1456f759609eab8affb3ef91a7e4b6ec1416d94f7740"


def _digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def test_config_values_are_frozen():
    assert _digest(load_config()) == FROZEN_CONFIG_SHA256


def test_phase4_threshold_and_features_are_frozen():
    models = REPO_ROOT / "models"
    assert _digest(json.loads((models / "threshold.json").read_text(encoding="utf-8"))) == FROZEN_THRESHOLD
    assert _digest(json.loads((models / "features.json").read_text(encoding="utf-8"))) == FROZEN_FEATURES


def test_phase4_model_file_is_frozen():
    data = (REPO_ROOT / "models" / "trade_filter.joblib").read_bytes()
    assert hashlib.sha256(data).hexdigest() == FROZEN_MODEL_SHA256
