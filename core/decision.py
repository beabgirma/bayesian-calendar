from dataclasses import dataclass

from core.network import build_model, query_outcomes
from core.params import ACTIONS, Profile


def utility(exam: str, stress: str, success_weight: float) -> float:
    return success_weight * (exam == "pass") + (1 - success_weight) * (stress == "low")


@dataclass(frozen=True)
class Recommendation:
    action: str
    expected_utilities: dict
    outcomes: dict


def recommend(profile: Profile, difficulties: dict, days: str, model=None) -> Recommendation:
    model = model or build_model(profile)
    outcomes, eus = {}, {}
    for a in ACTIONS:
        dist = query_outcomes(model, a, difficulties, days)
        outcomes[a] = dist
        eus[a] = sum(p * utility(e, s, profile.success_weight) for (e, s), p in dist.items())
    best = max(ACTIONS, key=lambda a: eus[a])
    return Recommendation(best, eus, outcomes)
