from itertools import product

from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination

try:
    from pgmpy.models import DiscreteBayesianNetwork as BayesNet
except ImportError:
    from pgmpy.models import BayesianNetwork as BayesNet

from core.params import ACTIONS, CONCEPTS, DAYS, DIFFICULTY, EXAM, MASTERY, STRESS, Profile


def diff_var(c: str) -> str:
    return f"Difficulty_{c}"


def mastery_var(c: str) -> str:
    return f"Mastery_{c}"


def _uniform(var: str, states: tuple) -> TabularCPD:
    n = len(states)
    return TabularCPD(var, n, [[1 / n]] * n, state_names={var: list(states)})


def _binary_cpd(var, states, parents, parent_states, p_second) -> TabularCPD:
    cols = list(product(*parent_states))
    second = [p_second(*col) for col in cols]
    first = [1 - p for p in second]
    names = {var: list(states), **{p: list(s) for p, s in zip(parents, parent_states)}}
    return TabularCPD(
        var, 2, [first, second],
        evidence=list(parents), evidence_card=[len(s) for s in parent_states],
        state_names=names,
    )


def build_model(profile: Profile) -> BayesNet:
    edges = [("Action", "Stress"), ("DaysLeft", "Stress")]
    for c in CONCEPTS:
        edges += [(diff_var(c), mastery_var(c)), ("Action", mastery_var(c)), (mastery_var(c), "ExamSuccess")]
    model = BayesNet(edges)

    cpds = [_uniform("Action", ACTIONS), _uniform("DaysLeft", DAYS)]
    for c in CONCEPTS:
        cpds.append(_uniform(diff_var(c), DIFFICULTY))
        cpds.append(_binary_cpd(
            mastery_var(c), MASTERY, (diff_var(c), "Action"), (DIFFICULTY, ACTIONS),
            lambda d, a: profile.p_mastery_high[d][a],
        ))

    m_vars = tuple(mastery_var(c) for c in CONCEPTS)
    cpds.append(_binary_cpd(
        "ExamSuccess", EXAM, m_vars, (MASTERY,) * len(CONCEPTS),
        lambda *ms: profile.p_pass_by_mastered[sum(m == "high" for m in ms)],
    ))
    cpds.append(_binary_cpd(
        "Stress", STRESS, ("Action", "DaysLeft"), (ACTIONS, DAYS),
        lambda a, d: profile.p_stress_high[a][d],
    ))

    model.add_cpds(*cpds)
    model.check_model()
    return model


def query_outcomes(model: BayesNet, action: str, difficulties: dict, days: str) -> dict:
    evidence = {"Action": action, "DaysLeft": days, **{diff_var(c): d for c, d in difficulties.items()}}
    joint = VariableElimination(model).query(["ExamSuccess", "Stress"], evidence=evidence, joint=True, show_progress=False)
    return {(e, s): float(joint.get_value(ExamSuccess=e, Stress=s)) for e in EXAM for s in STRESS}
