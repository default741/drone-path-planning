"""Tests for the experiment runner, the drawings and the command line."""

import json
from pathlib import Path

import matplotlib
import pytest

matplotlib.use("Agg")

from drone_planner import ORIGINAL_RULES, SimulationConfig, run_simulation  # noqa: E402
from drone_planner.cli import main  # noqa: E402
from drone_planner.experiments import (  # noqa: E402
    FOUND,
    Experiment,
    load_experiments,
    run_experiment,
    summarise,
    wilson_interval,
)
from drone_planner.visualization import save_flight  # noqa: E402

PROJECT = Path(__file__).parents[1]


def test_project_experiments_load():
    experiments = {
        item.name: item for item in load_experiments(PROJECT / "experiments" / "experiments.toml")
    }
    assert experiments["original"].config.rules == ORIGINAL_RULES
    assert not experiments["corrected_no_filter"].config.obstacle_filter.enabled


@pytest.mark.parametrize(
    "text", ["[a]\nrule = 'original'", "[a]\nrules = 'new'", "[a]\noverride = {speed = true}"]
)
def test_unknown_settings_are_rejected(tmp_path, text):
    file = tmp_path / "bad.toml"
    file.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError):
        load_experiments(file)


def test_summary_counts_add_up():
    records = run_experiment(Experiment("sample", SimulationConfig(), runs=30))
    summary = summarise(records)
    assert sum(summary["outcomes"].values()) == summary["runs"] == 30
    assert summary["outcomes"][FOUND] == summary["found"]


def test_worker_count_does_not_change_results():
    experiment = Experiment("sample", SimulationConfig(), runs=8)
    assert run_experiment(experiment, workers=1) == run_experiment(experiment, workers=2)


def test_wilson_interval():
    low, high = wilson_interval(584, 1000)
    assert (round(low, 3), round(high, 3)) == (0.553, 0.614)


def test_cli_plans_and_saves(tmp_path, capsys):
    picture = tmp_path / "plan.png"
    assert main(["run", "--seed", "8", "--no-show", "--save", str(picture)]) == 0
    assert picture.stat().st_size > 0
    assert "4 moves" in capsys.readouterr().out


def test_gif_can_be_saved(tmp_path):
    picture = tmp_path / "flight.gif"
    save_flight(run_simulation(SimulationConfig(seed=8)), picture)
    assert picture.read_bytes().startswith(b"GIF")


def test_cli_exit_codes(tmp_path, capsys):
    assert main(["run", "--seed", "2", "--no-show"]) == 1
    assert main(["run", "--grid-size", "1", "--no-show"]) == 2
    assert main(["run", "--seed", "8", "--no-show", "--save", str(tmp_path / "a.bmp")]) == 2
    assert "error:" in capsys.readouterr().err


def test_cli_experiment_writes_results(tmp_path):
    file = tmp_path / "small.toml"
    file.write_text("[small]\nruns = 5\n", encoding="utf-8")
    output = tmp_path / "out"
    assert main(["experiment", str(file), "--output", str(output), "--workers", "1"]) == 0
    assert json.loads((output / "summary.json").read_text("utf-8"))["small"]["runs"] == 5
    assert len((output / "small.csv").read_text("utf-8").splitlines()) == 6
