from dataclasses import dataclass
from datetime import date, timedelta

from core.decision import Recommendation, recommend
from core.network import build_model
from core.params import Profile, days_bucket


@dataclass(frozen=True)
class PlannedDay:
    day: date
    days_left: int
    bucket: str
    recommendation: Recommendation


def plan_until_exam(profile: Profile, difficulties: dict, exam_date: date, start_day: date) -> list:
    if start_day >= exam_date:
        raise ValueError("start day must be before the exam date")
    model = build_model(profile)
    plan, cache = [], {}
    day = start_day
    while day < exam_date:
        days_left = (exam_date - day).days
        bucket = days_bucket(days_left)
        if bucket not in cache:
            cache[bucket] = recommend(profile, difficulties, bucket, model=model)
        plan.append(PlannedDay(day, days_left, bucket, cache[bucket]))
        day += timedelta(days=1)
    return plan