from dataclasses import dataclass, field

CONCEPTS = ("C1", "C2", "C3")
ACTIONS = ("intense", "light", "rest")
DAYS = ("few", "some", "many")
DIFFICULTY = ("easy", "hard")
MASTERY = ("low", "high")
EXAM = ("fail", "pass")
STRESS = ("low", "high")

ACTION_HOURS = {"intense": 5, "light": 1, "rest": 0}


def days_bucket(days_left: int) -> str:
    if days_left <= 3:
        return "few"
    if days_left <= 7:
        return "some"
    return "many"


@dataclass(frozen=True)
class Profile:
    name: str
    p_mastery_high: dict = field(default_factory=lambda: {
        "easy": {"intense": 0.95, "light": 0.85, "rest": 0.80},
        "hard": {"intense": 0.75, "light": 0.45, "rest": 0.20},
    })
    p_pass_by_mastered: tuple = (0.05, 0.30, 0.65, 0.92)
    p_stress_high: dict = field(default_factory=lambda: {
        "intense": {"few": 0.85, "some": 0.55, "many": 0.35},
        "light": {"few": 0.40, "some": 0.25, "many": 0.15},
        "rest": {"few": 0.50, "some": 0.15, "many": 0.05},
    })
    success_weight: float = 0.7


def _shift(table: dict, delta: float) -> dict:
    return {d: {a: min(0.99, max(0.01, p + delta)) for a, p in row.items()} for d, row in table.items()}


AVERAGE = Profile("average")
STRUGGLING = Profile("struggling", p_mastery_high=_shift(AVERAGE.p_mastery_high, -0.20))
ADVANCED = Profile("advanced", p_mastery_high=_shift(AVERAGE.p_mastery_high, 0.10))
STRESS_AVERSE = Profile("stress_averse", success_weight=0.5)

PROFILES = {p.name: p for p in (AVERAGE, STRUGGLING, ADVANCED, STRESS_AVERSE)}
