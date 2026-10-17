"""Failure-path checks for scientific records; these tests do not load weights."""
import json
from types import SimpleNamespace

import numpy as np
import pytest
import torch

import run_experiment
from model_ops import Engine
from run_experiment import Run


def empty_run(path):
    run = Run.__new__(Run)
    run.run, run.rows = path, []
    return run


def test_record_and_logits_survive_a_failure_immediately_after_append(tmp_path):
    run = empty_run(tmp_path)
    with pytest.raises(RuntimeError):
        run.append({"id": "example"}, {"layer": 7, "alpha": 0.5}, np.array([1.0, 2.0], dtype=np.float32), "smoke")
        raise RuntimeError("simulated later-stage failure")
    record = json.loads((tmp_path / "results.jsonl").read_text())
    with np.load(tmp_path / record["logits_file"]) as saved:
        assert np.array_equal(saved[record["logits_key"]], np.array([1.0, 2.0], dtype=np.float32))


def test_vector_write_failure_cannot_create_a_claimed_jsonl_record(tmp_path, monkeypatch):
    run = empty_run(tmp_path)
    def fail(*args, **kwargs):
        raise OSError("simulated failed vector write")
    monkeypatch.setattr(run_experiment, "save_logits", fail)
    with pytest.raises(OSError):
        run.append({"id": "example"}, {"layer": 7, "alpha": 0.5}, np.ones(2), "smoke")
    assert not (tmp_path / "results.jsonl").exists()


def test_nonfinite_logits_stop_before_scoring():
    engine = Engine.__new__(Engine)
    engine.device, engine.forward_calls = torch.device("cpu"), 0
    engine.model = lambda **kwargs: SimpleNamespace(logits=torch.tensor([[[float("nan")]]]))
    with pytest.raises(FloatingPointError):
        engine.forward([1, 2, 3])
