import re
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from core.params import ACTION_HOURS

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]
TAG_KEY = "bayesianCalendarExam"
DEFAULT_TZ = "America/Vancouver"


def exam_key(exam_name: str, exam_date: date) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", exam_name.strip().lower()).strip("-")
    return f"{slug}-{exam_date.isoformat()}"


def plan_event(rec, exam_name: str, exam_date: date, day: date, start: time = time(10, 0), tz: str = DEFAULT_TZ) -> dict:
    if day >= exam_date:
        raise ValueError("study day must be before the exam date")
    ranked = sorted(rec.expected_utilities.items(), key=lambda kv: kv[1], reverse=True)
    eu_text = ", ".join(f"{a}={eu:.3f}" for a, eu in ranked)
    event = {
        "description": f"Recommended by Bayesian Calendar for {exam_name} on {exam_date.isoformat()}.\nExpected utilities: {eu_text}",
        "extendedProperties": {"private": {TAG_KEY: f"{exam_key(exam_name, exam_date)}@{day.isoformat()}"}},
    }
    hours = ACTION_HOURS[rec.action]
    if hours == 0:
        event["summary"] = f"Rest day before {exam_name}"
        event["start"] = {"date": day.isoformat()}
        event["end"] = {"date": (day + timedelta(days=1)).isoformat()}
        return event
    begin = datetime.combine(day, start, tzinfo=ZoneInfo(tz))
    finish = begin + timedelta(hours=hours)
    if finish.date() != day:
        raise ValueError(f"a {hours}h block starting at {start} runs past midnight")
    event["summary"] = f"{rec.action.capitalize()} study: {exam_name} ({hours}h)"
    event["start"] = {"dateTime": begin.isoformat(), "timeZone": tz}
    event["end"] = {"dateTime": finish.isoformat(), "timeZone": tz}
    return event


def get_service(credentials_path: str = "credentials.json", token_path: str = "token.json"):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    token = Path(token_path)
    creds = Credentials.from_authorized_user_file(str(token), SCOPES) if token.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        token.write_text(creds.to_json())
    return build("calendar", "v3", credentials=creds)


def write_plan(service, event: dict, calendar_id: str = "primary") -> dict:
    key = event["extendedProperties"]["private"][TAG_KEY]
    events = service.events()
    existing = events.list(calendarId=calendar_id, privateExtendedProperty=f"{TAG_KEY}={key}").execute()
    for old in existing.get("items", []):
        events.delete(calendarId=calendar_id, eventId=old["id"]).execute()
    return events.insert(calendarId=calendar_id, body=event).execute()
