"""Task-form qualification must stop expansion without filtering word senses."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from run_experiment import Run


def fake_run(folder, texts):
    run = Run.__new__(Run)
    run.run = Path(folder)
    run.cases = [{"id": str(i), "split": "exploration"} for i in range(len(texts))]
    run.protocol = {"taskability_gate": {"maximum_characters": 8, "minimum_exploration_passes": len(texts)}}
    run.baseline = lambda case: ({"generation": {"text": texts[int(case["id"])]}}, None)
    run.checks = []
    run.write_status = lambda *args, **kwargs: None
    return run


def test_english_or_long_outputs_stop_before_expansion():
    with TemporaryDirectory() as folder:
        run = fake_run(folder, ["bank", "蝙蝠在洞穴中倒挂着。"])
        with pytest.raises(AssertionError):
            run.taskability()
        report = json.loads((Path(folder) / "taskability.json").read_text())
        assert report["status"] == "FAIL"
        assert report["interventions_at_qualification"] == report["validation_generations"] == 0
        assert len(report["observations"]) == 2


def test_gate_accepts_chinese_form_without_selecting_correct_sense():
    with TemporaryDirectory() as folder:
        run = fake_run(folder, ["银行", "河岸", "“堤岸”。"])
        run.taskability()
        report = json.loads((Path(folder) / "taskability.json").read_text())
        assert report["status"] == "QUALIFIED"
        assert report["chinese_short_answers"] == 3
        assert len(run.cases) == len(report["observations"]) == 3
