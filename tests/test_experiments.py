import pytest

pytest.importorskip("pgmpy")

from core.params import ACTIONS, DAYS, PROFILES
from experiments import SCENARIOS, decision_grid, flip_points, mastery_sweep, n_hard, weight_sweep
from tests.oracle import brute_force_eu


@pytest.fixture(scope="module")
def grid():
    return decision_grid()


def test_grid_covers_every_profile_scenario_and_bucket(grid):
    assert len(grid) == len(PROFILES) * len(SCENARIOS) * len(DAYS)


def test_grid_agrees_with_oracle(grid):
    for r in grid:
        diffs = {c: r[c] for c in ("C1", "C2", "C3")}
        oracle = brute_force_eu(PROFILES[r["profile"]], diffs, r["days"])
        assert r["best"] == max(oracle, key=oracle.get)


def test_every_action_is_chosen_somewhere(grid):
    assert {r["best"] for r in grid} == set(ACTIONS)


def test_concepts_are_exchangeable(grid):
    seen = {}
    for r in grid:
        key = (r["profile"], r["days"], r["n_hard"])
        assert seen.setdefault(key, r["best"]) == r["best"]


def test_difficulty_changes_the_decision(grid):
    for name in PROFILES:
        assert len({r["best"] for r in grid if r["profile"] == name}) >= 2


def test_weight_extremes_reduce_to_single_objective():
    stress = PROFILES["average"].p_stress_high
    for r in weight_sweep(step=0.5):
        if r["w"] == 0:
            assert r["best"] == min(ACTIONS, key=lambda a: stress[a][r["days"]])
        if r["w"] == 1:
            assert r["best"] == "intense"


def test_flip_points_detect_changes():
    rows = [{"w": 0.1, "n_hard": 0, "days": "few", "best": "rest"},
            {"w": 0.2, "n_hard": 0, "days": "few", "best": "light"}]
    assert flip_points(rows, "w") == [{"n_hard": 0, "days": "few", "from": "rest", "to": "light", "w_between": "0.10-0.20"}]


def test_mastery_sweep_probabilities_stay_valid():
    for r in mastery_sweep(step=0.25):
        assert all(0 <= r[f"eu_{a}"] <= 1 for a in ACTIONS)