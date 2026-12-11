from datetime import date, datetime, time
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from adapters.google_calendar import DEFAULT_TZ, TAG_KEY, exam_key, plan_event, write_plan

EXAM_DATE = date(2026, 12, 10)
DAY = date(2026, 12, 9)
VAN = ZoneInfo(DEFAULT_TZ)
EUS = {"intense": 0.61, "light": 0.58, "rest": 0.40}


def rec(action):
    return SimpleNamespace(action=action, expected_utilities=EUS)


def at(event, end):
    return datetime.fromisoformat(event[end]["dateTime"])


def test_intense_is_five_hour_block_day_before():
    event = plan_event(rec("intense"), "COSC 329 Final", EXAM_DATE, DAY)
    assert at(event, "start") == datetime(2026, 12, 9, 10, 0, tzinfo=VAN)
    assert at(event, "end") == datetime(2026, 12, 9, 15, 0, tzinfo=VAN)
    assert event["start"]["timeZone"] == DEFAULT_TZ
    assert "(5h)" in event["summary"]


def test_light_is_one_hour_block():
    event = plan_event(rec("light"), "COSC 329 Final", EXAM_DATE, DAY, start=time(18, 30))
    assert at(event, "start") == datetime(2026, 12, 9, 18, 30, tzinfo=VAN)
    assert at(event, "end") == datetime(2026, 12, 9, 19, 30, tzinfo=VAN)


def test_rest_is_all_day_with_exclusive_end():
    event = plan_event(rec("rest"), "COSC 329 Final", EXAM_DATE, DAY)
    assert event["start"] == {"date": "2026-12-09"}
    assert event["end"] == {"date": "2026-12-10"}
    assert event["summary"].startswith("Rest day")


def test_description_ranks_expected_utilities():
    event = plan_event(rec("intense"), "COSC 329 Final", EXAM_DATE, DAY)
    assert "intense=0.610, light=0.580, rest=0.400" in event["description"]


def test_block_past_midnight_rejected():
    with pytest.raises(ValueError):
        plan_event(rec("intense"), "COSC 329 Final", EXAM_DATE, DAY, start=time(21, 0))


def test_exam_key_is_normalized():
    assert exam_key("  COSC 329: Final!! ", EXAM_DATE) == "cosc-329-final-2026-12-10"
    assert exam_key("cosc 329 final", EXAM_DATE) == exam_key("COSC-329 Final", EXAM_DATE)


class FakeEvents:
    def __init__(self, stored):
        self.stored = stored
        self.calls = []

    def _run(self, result):
        return SimpleNamespace(execute=lambda: result)

    def list(self, calendarId, privateExtendedProperty):
        self.calls.append(("list", privateExtendedProperty))
        key = privateExtendedProperty.split("=", 1)[1]
        items = [e for e in self.stored if e["extendedProperties"]["private"][TAG_KEY] == key]
        return self._run({"items": items})

    def delete(self, calendarId, eventId):
        self.calls.append(("delete", eventId))
        self.stored[:] = [e for e in self.stored if e["id"] != eventId]
        return self._run(None)

    def insert(self, calendarId, body):
        self.calls.append(("insert", body["summary"]))
        created = {**body, "id": f"id{len(self.stored) + 1}"}
        self.stored.append(created)
        return self._run(created)


def fake_service(stored):
    events = FakeEvents(stored)
    return SimpleNamespace(events=lambda: events), events


def test_write_plan_replaces_previous_event_for_same_exam():
    stored = []
    service, events = fake_service(stored)
    write_plan(service, plan_event(rec("light"), "COSC 329 Final", EXAM_DATE, DAY))
    write_plan(service, plan_event(rec("intense"), "COSC 329 Final", EXAM_DATE, DAY))
    assert len(stored) == 1
    assert stored[0]["summary"].startswith("Intense")
    assert ("delete", "id1") in events.calls


def test_write_plan_keeps_other_exams():
    stored = []
    service, _ = fake_service(stored)
    write_plan(service, plan_event(rec("light"), "COSC 329 Final", EXAM_DATE, DAY))
    write_plan(service, plan_event(rec("rest"), "COSC 407 Final", date(2026, 12, 15), DAY))
    assert len(stored) == 2


def test_event_lands_on_study_day_not_exam_eve():
    event = plan_event(rec("intense"), "COSC 329 Final", EXAM_DATE, date(2026, 11, 30))
    assert at(event, "start") == datetime(2026, 11, 30, 10, 0, tzinfo=VAN)
    rest = plan_event(rec("rest"), "COSC 329 Final", EXAM_DATE, date(2026, 11, 30))
    assert rest["start"] == {"date": "2026-11-30"} and rest["end"] == {"date": "2026-12-01"}


def test_study_day_on_or_after_exam_rejected():
    with pytest.raises(ValueError):
        plan_event(rec("light"), "COSC 329 Final", EXAM_DATE, EXAM_DATE)


def test_write_plan_keeps_other_days_of_same_exam():
    stored = []
    service, _ = fake_service(stored)
    write_plan(service, plan_event(rec("intense"), "COSC 329 Final", EXAM_DATE, date(2026, 12, 7)))
    write_plan(service, plan_event(rec("light"), "COSC 329 Final", EXAM_DATE, date(2026, 12, 8)))
    write_plan(service, plan_event(rec("rest"), "COSC 329 Final", EXAM_DATE, date(2026, 12, 8)))
    assert sorted(e["summary"].split()[0] for e in stored) == ["Intense", "Rest"]
