import re
from datetime import date, timedelta
from typing import cast

from ministry_scheduler.models import Event


def build_events(
    templates: dict[str, dict[str, object]],
    calendar: dict[str, object],
) -> list[Event]:
    start_date_text = calendar["start_date"]
    end_date_text = calendar["end_date"]

    if not isinstance(start_date_text, str):
        raise TypeError("calendar start_date must be a string")
    if not isinstance(end_date_text, str):
        raise TypeError("calendar end_date must be a string")

    start_date = date.fromisoformat(start_date_text)
    end_date = date.fromisoformat(end_date_text)

    recurring_weekly = cast(
        list[dict[str, object]],
        calendar["recurring_weekly"],
    )
    special_events = cast(
        list[dict[str, object]],
        calendar["special_events"],
    )

    event_list: list[Event] = []
    current_date = start_date

    while current_date <= end_date:
        weekday = current_date.strftime("%A")

        for weekly_event in recurring_weekly:
            if weekday == cast(str, weekly_event["day_of_week"]):
                skip_dates = cast(
                    list[str],
                    weekly_event.get("skip_dates", []),
                )
                if current_date.isoformat() in skip_dates:
                    continue

                template_id = cast(str, weekly_event["template_id"])
                event_list.append(
                    _build_event(
                        templates[template_id],
                        weekly_event,
                        current_date,
                    )
                )

        current_date += timedelta(days=1)

    for special_event in special_events:
        event_date = date.fromisoformat(cast(str, special_event["date"]))
        template_id = cast(str, special_event["template_id"])
        event_list.append(
            _build_event(templates[template_id], special_event, event_date)
        )

    event_ids: set[str] = set()
    for event in event_list:
        if event.id in event_ids:
            raise ValueError(f"Duplicate generated event ID: {event.id}")
        event_ids.add(event.id)

    event_list.sort(
        key=lambda event: (
            event.date,
            event.time,
            event.location,
            event.title,
        )
    )
    return event_list

def _build_event(
    template: dict[str, object],
    event_details: dict[str, object],
    event_date: date,
) -> Event:
    event_time = cast(str, event_details["time"])
    title = cast(str, event_details["title"])
    location = cast(str, event_details["location"])
    template_id = cast(str, event_details["template_id"])

    event_id = _build_event_id(event_date, event_time, location, title)

    event_roles = cast(dict[str, int], template["roles"]).copy()
    extra_roles = cast(dict[str, int], event_details.get("extra_roles", {}))

    for role, count in extra_roles.items():
        event_roles[role] = event_roles.get(role, 0) + count

    return Event(
        id=event_id,
        date=event_date.isoformat(),
        time=event_time,
        title=title,
        template_id=template_id,
        location=location,
        roles=event_roles,
        auto_schedule=cast(bool, template["auto_schedule"]),
        is_major_feast=cast(bool, template["is_major_feast"]),
    )

def _build_event_id(
    event_date: date,
    event_time: str,
    location: str,
    title: str,
) -> str:
    label = re.sub(r"[^a-z0-9]+", "-", f"{location}-{title}".lower()).strip("-")
    time_part = event_time.replace(":", "")
    return f"evt-{event_date:%Y%m%d}-{time_part}-{label}"
