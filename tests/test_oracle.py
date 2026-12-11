import pytest

from core.params import ADVANCED, AVERAGE, PROFILES, STRESS_AVERSE, STRUGGLING, days_bucket
from tests.oracle import brute_force_eu

ALL_EASY = {"C1": "easy", "C2": "easy", "C3": "easy"}
ALL_HARD = {"C1": "hard", "C2": "hard", "C3": "hard"}
ONE_HARD = {"C1": "easy", "C2": "easy", "C3": "hard"}


def best(eus):
    return max(eus, key=eus.get)


@pytest.mark.parametrize("profile", PROFILES.values(), ids=PROFILES.keys())
def test_probabilities_are_valid(profile):
    for row in profile.p_mastery_high.values():
        assert all(0 < p < 1 for p in row.values())
    for row in profile.p_stress_high.values():
        assert all(0 < p < 1 for p in row.values())
    assert list(profile.p_pass_by_mastered) == sorted(profile.p_pass_by_mastered)
    assert 0 <= profile.success_weight <= 1


def test_mastery_is_monotonic_in_effort():
    for row in AVERAGE.p_mastery_high.values():
        assert row["intense"] > row["light"] > row["rest"]


@pytest.mark.parametrize("days,expected", [(0, "few"), (3, "few"), (4, "some"), (7, "some"), (8, "many"), (30, "many")])
def test_days_bucket_boundaries(days, expected):
    assert days_bucket(days) == expected


def test_harder_concepts_push_toward_intense():
    assert best(brute_force_eu(AVERAGE, ALL_EASY, "some")) != "intense"
    assert best(brute_force_eu(AVERAGE, ALL_HARD, "some")) == "intense"


def test_all_three_actions_are_reachable():
    chosen = {
        best(brute_force_eu(p, d, days))
        for p in PROFILES.values()
        for d in (ALL_EASY, ONE_HARD, ALL_HARD)
        for days in ("few", "some", "many")
    }
    assert chosen == {"intense", "light", "rest"}


def test_advanced_student_can_rest_when_concepts_are_easy():
    assert best(brute_force_eu(ADVANCED, ALL_EASY, "many")) == "rest"


def test_stress_averse_avoids_cramming_close_to_exam():
    assert best(brute_force_eu(AVERAGE, ALL_HARD, "few")) == "intense"
    assert best(brute_force_eu(STRESS_AVERSE, ALL_HARD, "few")) != "intense"


def test_struggling_student_has_lower_expected_utility():
    for a, eu in brute_force_eu(STRUGGLING, ONE_HARD, "some").items():
        assert eu < brute_force_eu(AVERAGE, ONE_HARD, "some")[a]


def test_hand_calculation_average_all_easy_many_days_rest():
    p = 0.80
    p_k = [(1 - p) ** 3, 3 * p * (1 - p) ** 2, 3 * p ** 2 * (1 - p), p ** 3]
    p_pass = sum(pk * pp for pk, pp in zip(p_k, (0.05, 0.30, 0.65, 0.92)))
    assert p_pass == pytest.approx(0.74984)
    assert brute_force_eu(AVERAGE, ALL_EASY, "many")["rest"] == pytest.approx(0.7 * 0.74984 + 0.3 * 0.95)
