from itertools import product

from core.params import ACTIONS, CONCEPTS, Profile


def brute_force_eu(profile: Profile, difficulties: dict, days: str) -> dict:
    eus = {}
    for a in ACTIONS:
        p_pass = 0.0
        for ms in product((0, 1), repeat=len(CONCEPTS)):
            p = 1.0
            for m, c in zip(ms, CONCEPTS):
                ph = profile.p_mastery_high[difficulties[c]][a]
                p *= ph if m else 1 - ph
            p_pass += p * profile.p_pass_by_mastered[sum(ms)]
        p_low_stress = 1 - profile.p_stress_high[a][days]
        w = profile.success_weight
        eus[a] = w * p_pass + (1 - w) * p_low_stress
    return eus
