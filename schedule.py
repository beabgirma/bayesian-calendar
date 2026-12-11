import argparse
import warnings
warnings.filterwarnings("ignore", category=FutureWarning, module="pgmpy")
from datetime import date, time

from adapters.google_calendar import get_service, plan_event, write_plan
from core.decision import recommend
from core.planner import plan_until_exam
from core.params import CONCEPTS, DIFFICULTY, PROFILES, days_bucket, ACTION_HOURS


def main():
    parser = argparse.ArgumentParser(description="Recommend a study block and write it to Google Calendar.")
    parser.add_argument("exam")
    parser.add_argument("exam_date", type=date.fromisoformat, help="YYYY-MM-DD")
    parser.add_argument("--difficulty", nargs=len(CONCEPTS), choices=DIFFICULTY, required=True)
    parser.add_argument("--profile", default="average", choices=sorted(PROFILES))
    parser.add_argument("--start", type=time.fromisoformat, default=time(10, 0), help="HH:MM")
    parser.add_argument("--day", type=date.fromisoformat, default=date.today(), help="study day, YYYY-MM-DD (default: today)")
    parser.add_argument("--plan", action="store_true", help="schedule every day from --day until the exam")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    days_left = (args.exam_date - args.day).days
    if days_left < 1:
        parser.error("exam_date must be after the study day")

    difficulties = dict(zip(CONCEPTS, args.difficulty))
    if args.plan:
        run_plan(args, difficulties)
        return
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

def run_plan(args, difficulties):
    plan = plan_until_exam(PROFILES[args.profile], difficulties, args.exam_date, args.day)
    events = [plan_event(p.recommendation, args.exam, args.exam_date, p.day, start=args.start) for p in plan]
    hours = sum(ACTION_HOURS[p.recommendation.action] for p in plan)
    print(f"Plan for {args.exam} on {args.exam_date}, difficulties {difficulties}, profile {args.profile}")
    for p, event in zip(plan, events):
        print(f"  {p.day}  {p.days_left:>2} left ({p.bucket:<4})  {event['summary']}")
    print(f"Total study time: {hours}h over {len(plan)} days")
    if args.dry_run:
        return
    service = get_service()
    for event in events:
        write_plan(service, event)
    print(f"Added {len(events)} events to Google Calendar")

if __name__ == "__main__":
    main()
