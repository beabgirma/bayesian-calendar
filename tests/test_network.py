import pytest

pytest.importorskip("pgmpy")

from core.decision import recommend
from core.network import build_model
from core.params import PROFILES
from tests.oracle import brute_force_eu

SCENARIOS = [
    {"C1": e1, "C2": e2, "C3": e3}
    for e1 in ("easy", "hard") for e2 in ("easy", "hard") for e3 in ("easy", "hard")
]


@pytest.mark.parametrize("name", PROFILES.keys())
def test_model_is_valid(name):
    assert build_model(PROFILES[name]).check_model()


@pytest.mark.parametrize("name", PROFILES.keys())
@pytest.mark.parametrize("days", ("few", "some", "many"))
def test_pgmpy_matches_brute_force(name, days):
    profile = PROFILES[name]
    model = build_model(profile)
    for diffs in SCENARIOS:
        rec = recommend(profile, diffs, days, model=model)
        oracle = brute_force_eu(profile, diffs, days)
        for a in oracle:
            assert rec.expected_utilities[a] == pytest.approx(oracle[a], abs=1e-9)
        assert rec.action == max(oracle, key=oracle.get)


def test_outcome_distribution_sums_to_one():
    profile = PROFILES["average"]
    rec = recommend(profile, SCENARIOS[3], "some")
    for dist in rec.outcomes.values():
        assert sum(dist.values()) == pytest.approx(1.0)
