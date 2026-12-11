# Bayesian Calendar

COSC 329 (Learning Analytics, UBC Okanagan, 2026W1) term project, **Bayesian Study Planner, 1-person option**. Author: Beab Yifrashewa.

Given an exam date and the difficulty of three course concepts, the system uses a hand-built Bayesian network and expected-utility decision making to choose one of three study actions for a day (a 5-hour intense block, a 1-hour light review, or a rest day), then writes that action to Google Calendar. With `--plan` it schedules every day from today until the exam.

## Status

| Spec requirement (1-person option) | Status | Where |
|---|---|---|
| Bayes net modelling the difficulty of 3+ concepts, about 10 variables or fewer | Done (10 variables) | `core/network.py` |
| Handcrafted CPTs with explanations | Done | `core/params.py`, report section 4 |
| Inference task and query variables documented | Done | `core/network.py::query_outcomes`, report section 5 |
| 3+ actions | Done (intense / light / rest) | `core/params.py` |
| Utility over exam success and stress, depending on the query variables | Done | `core/decision.py::utility` |
| Built-in inference algorithm | Done (pgmpy `VariableElimination`) | `core/network.py` |
| Expected utility per action, take the best action | Done | `core/decision.py::recommend` |
| Calendar API integration | Done (Google Calendar API v3, OAuth) | `adapters/google_calendar.py`, `schedule.py` |
| Study plan up to the exam | Done (`--plan`) | `core/planner.py` |
| Simulated student types, showing the system adapts | Done (4 types x 8 difficulty combinations x 3 time buckets) | `core/params.py`, `experiments.py`, `results/` |
| Different concept difficulties lead to different actions | Done, verified by tests | `tests/test_experiments.py` |
| Sensitivity analysis (extra) | Done (utility weight and mastery shift) | `experiments.py`, `results/flips_*.csv` |

### Known bugs and limitations

- **No memory between days.** Each day's decision is made from scratch. Studying on Monday doesn't raise Tuesday's mastery, so a plan can recommend 5 hours a day for a week (38 hours for the 10-day example below). A dynamic Bayes net would fix this.
- **Days left is bucketed** (few ≤ 3, some 4–7, many ≥ 8), so the recommendation only changes at bucket edges.
- **The three concepts share one CPT**, so only *how many* are hard matters, not *which* ones.
- **Current stress is an outcome, not an input.** The user can't tell the system "I'm already stressed today."
- **Near-ties.** Some decisions are won by less than 0.001 expected utility (see `margin` in `results/decisions.csv`). Small CPT changes would flip them.
- **Google OAuth app is in Testing mode**, so `token.json` expires after 7 days and you have to sign in again. Only test users added in the Google Cloud console can authorize.

## Setup

Python 3.10+ (tested on Python 3.13 on macOS and Windows).

```bash
git clone https://github.com/beabgirma/bayesian-calendar.git
cd bayesian-calendar
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Running it

**Without Google (anyone can run this):** `--dry-run` prints the decision and skips the calendar.

```bash
python schedule.py "COSC 329 Final" 2026-12-20 --day 2026-12-10 --difficulty hard easy easy --dry-run
python schedule.py "COSC 329 Final" 2026-12-20 --day 2026-12-10 --difficulty hard easy easy --plan --dry-run
python schedule.py "COSC 329 Final" 2026-12-20 --day 2026-12-10 --difficulty easy easy easy --profile advanced --dry-run
```

Options: `--profile {average,struggling,advanced,stress_averse}`, `--start HH:MM` (block start time, default 10:00), `--day YYYY-MM-DD` (default today), `--plan` (every day until the exam).

**With Google Calendar:**
1. In Google Cloud Console, create a project and enable the Google Calendar API.
2. Create an OAuth client ID of type *Desktop app*, download it, and save it as `credentials.json` in the repo root. It is git-ignored.
3. Under the OAuth consent screen, add your Google account as a test user.
4. Run the same commands without `--dry-run`. A browser window opens once for sign-in, and `token.json` is saved.

Events are tagged with a private property `exam-name-date@study-day`. Re-running for the same exam and day replaces that day's event instead of duplicating it.

**Simulations and sensitivity analysis:**

```bash
python experiments.py --plots      # writes everything in results/
```

## Tests

```bash
python -m pytest -q                # 57 tests, about 3 seconds
```

| File | What it checks | Pass criterion |
|---|---|---|
| `tests/test_oracle.py` | CPTs are valid probabilities; day-bucket boundaries; one expected utility worked out by hand (average student, all concepts easy, many days, rest = 0.8099); expected behaviour (harder concepts lead to intense, all 3 actions reachable, an advanced student can rest, a stress-averse student avoids cramming) | exact, or to within 1e-9 for the hand value |
| `tests/test_network.py` | each model passes `check_model()`; pgmpy's expected utilities match the brute-force oracle on all 96 profile x difficulty x time combinations; outcome distributions sum to 1 | equal to within 1e-9 |
| `tests/test_planner.py` | the plan covers every day before the exam, each day's action matches the oracle, and invalid dates are rejected | exact |
| `tests/test_experiments.py` | the simulation grid is complete and agrees with the oracle, every action is chosen somewhere, difficulty changes the decision for every student type, concepts are exchangeable, and w = 0 / w = 1 reduce to single objectives | exact |
| `tests/test_google_calendar.py` | event times, durations and all-day rest events; the time zone; replace-not-duplicate behaviour; separate days and exams kept apart. Uses a fake calendar service, so no network is needed | exact |

The oracle doesn't use pgmpy, so agreement between the two checks the CPT column ordering, which is the easiest thing to get wrong in pgmpy.

All test data is generated in the test files themselves. The simulation outputs are in `results/` and come out the same on macOS and Windows.

## File structure

```
core/params.py               every probability, the actions, the time buckets and the 4 student types, in one place
core/network.py              builds the 10-variable Bayes net (pgmpy) and runs the inference query
core/decision.py             utility function, expected utility per action, best action
core/planner.py              day-by-day plan from a start day to the exam
adapters/google_calendar.py  turns a recommendation into a Calendar event; OAuth; replace-not-duplicate writes
schedule.py                  command-line entry point (single day or --plan)
experiments.py               student-type simulation grid and sensitivity sweeps, written to CSV
plots.py                     figures for the report
results/                     decisions.csv, sweep_*.csv, flips_*.csv, summary.txt, *.png
tests/                       pytest suite (see above)
```

## Model at a glance

```
Difficulty_C1  Difficulty_C2  Difficulty_C3      Action        DaysLeft
      \              |              /         /   |   \           |
   Mastery_C1   Mastery_C2   Mastery_C3  <---     |    \----> Stress <-/
          \          |          /                 |
           ---> ExamSuccess <---                  (Action also feeds every Mastery node)
```

Query: P(ExamSuccess, Stress | Action = a, DaysLeft, Difficulty_C1..C3) for each action a.
Utility: U = w · [pass] + (1 − w) · [low stress], with w = 0.7 (0.5 for the stress-averse type).
Decision: a* = argmax over a of Σ P(e, s | a, evidence) · U(e, s).


