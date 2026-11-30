import argparse
import warnings
warnings.filterwarnings("ignore", category=FutureWarning, module="pgmpy")
from datetime import date, time

from adapters.google_calendar import get_service, plan_event, write_plan
from core.decision import recommend
from core.params import CONCEPTS, DIFFICULTY, PROFILES, days_bucket


def main():
    parser = argparse.ArgumentParser(description="Recommend a study block and write it to Google Calendar.")
    parser.add_argument("exam")
    parser.add_argument("exam_date", type=date.fromisoformat, help="YYYY-MM-DD")
    parser.add_argument("--difficulty", nargs=len(CONCEPTS), choices=DIFFICULTY, required=True)
    parser.add_argument("--profile", default="average", choices=sorted(PROFILES))
    parser.add_argument("--start", type=time.fromisoformat, default=time(10, 0), help="HH:MM")
    parser.add_argument("--day", type=date.fromisoformat, default=date.today(), help="study day, YYYY-MM-DD (default: today)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    days_left = (args.exam_date - args.day).days
    if days_left < 1:
        parser.error("exam_date must be after the study day")

    difficulties = dict(zip(CONCEPTS, args.difficulty))
    rec = recommend(PROFILES[args.profile], difficulties, days_bucket(days_left))
    event = plan_event(rec, args.exam, args.exam_date, args.day, start=args.start)

    print(f"{days_left} days left ({days_bucket(days_left)}), difficulties {difficulties}, profile {args.profile}")
    for action, eu in sorted(rec.expected_utilities.items(), key=lambda kv: kv[1], reverse=True):
        print(f"  EU({action}) = {eu:.3f}")
    print(f"Recommendation: {rec.action} -> {event['summary']}")

    if args.dry_run:
        return
    created = write_plan(get_service(), event)
    print(f"Added to Google Calendar: {created.get('htmlLink')}")


if __name__ == "__main__":
    main()
