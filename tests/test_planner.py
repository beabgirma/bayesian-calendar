from datetime import date

import pytest

pytest.importorskip("pgmpy")

from core.params import PROFILES
from core.planner import plan_until_exam
from tests.oracle import brute_force_eu

HARD1 = {"C1": "hard", "C2": "easy", "C3": "easy"}


def test_plan_covers_every_day_before_exam():
    plan = plan_until_exam(PROFILES["average"], HARD1, date(2026, 12, 20), date(2026, 12, 10))
    assert [p.day for p in plan][0] == date(2026, 12, 10)
    assert [p.day for p in plan][-1] == date(2026, 12, 19)
    assert [p.days_left for p in plan] == list(range(10, 0, -1))


def test_plan_matches_brute_force_each_day():
    profile = PROFILES["average"]
    for p in plan_until_exam(profile, HARD1, date(2026, 12, 20), date(2026, 12, 10)):
        oracle = brute_force_eu(profile, HARD1, p.bucket)
        assert p.recommendation.action == max(oracle, key=oracle.get)


def test_plan_eases_off_close_to_exam_for_one_hard_concept():
    plan = plan_until_exam(PROFILES["average"], HARD1, date(2026, 12, 20), date(2026, 12, 10))
    actions = {p.bucket: p.recommendation.action for p in plan}
    assert actions == {"many": "intense", "some": "intense", "few": "light"}


def test_plan_rejects_start_on_exam_day():
    with pytest.raises(ValueError):
        plan_until_exam(PROFILES["average"], HARD1, date(2026, 12, 20), date(2026, 12, 20))