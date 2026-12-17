from ministry_scheduler.calendar_builder import build_events


def make_template(roles: dict[str, int] | None = None) -> dict[str, object]:
    return {
        "name": "Test Mass",
        "category": "service",
        "is_major_feast": False,
        "auto_schedule": True,
        "roles": roles if roles is not None else {"Cantor": 1},
    }


def make_calendar(
    start_date: str,
    end_date: str,
    recurring_weekly: list[dict[str, object]] | None = None,
    special_events: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "quarter_label": "test",
        "start_date": start_date,
        "end_date": end_date,
        "recurring_weekly": recurring_weekly or [],
        "special_events": special_events or [],
    }


def make_weekly_entry(
    day_of_week: str,
    time: str,
    title: str,
    location: str = "Church",
    skip_dates: list[str] | None = None,
) -> dict[str, object]:
    entry: dict[str, object] = {
        "day_of_week": day_of_week,
        "time": time,
        "title": title,
        "template_id": "test_mass",
        "location": location,
    }
    if skip_dates is not None:
        entry["skip_dates"] = skip_dates
    return entry


def make_special_entry(
    date: str,
    time: str,
    title: str,
    location: str = "Church",
    extra_roles: dict[str, int] | None = None,
) -> dict[str, object]:
    event: dict[str, object] = {
        "date": date,
        "time": time,
        "title": title,
        "template_id": "test_mass",
        "location": location,
    }
    if extra_roles is not None:
        event["extra_roles"] = extra_roles
    return event


def test_recurring_events_expand_on_matching_weekdays_inclusive():
    templates = {"test_mass": make_template()}
    calendar = make_calendar(
        "2026-12-01",  # Tuesday
        "2026-12-07",  # Monday
        recurring_weekly=[
            make_weekly_entry("Tuesday", "08:30", "Tuesday Mass"),
            make_weekly_entry("Sunday", "08:30", "Sunday Mass"),
            make_weekly_entry("Monday", "08:30", "Monday Mass"),
        ],
    )

    events = build_events(templates, calendar)

    assert [event.date for event in events] == [
        "2026-12-01",
        "2026-12-06",
        "2026-12-07",
    ]


def test_multiple_recurring_entries_on_same_weekday_all_build():
    templates = {"test_mass": make_template()}
    calendar = make_calendar(
        "2026-12-06",
        "2026-12-06",
        recurring_weekly=[
            make_weekly_entry("Sunday", "08:30", "Sunday Morning Mass"),
            make_weekly_entry("Sunday", "10:30", "Sunday Late Mass"),
        ],
    )

    events = build_events(templates, calendar)

    assert len(events) == 2
    assert [event.time for event in events] == ["08:30", "10:30"]


def test_concurrent_special_events_are_added_once_each():
    templates = {"test_mass": make_template()}
    calendar = make_calendar(
        "2026-12-01",
        "2026-12-31",
        special_events=[
            make_special_entry(
                "2026-12-24", "16:30", "Christmas Eve Mass", "Church"
            ),
            make_special_entry(
                "2026-12-24", "16:30", "Christmas Eve Mass", "MPR"
            ),
        ],
    )

    events = build_events(templates, calendar)

    assert len(events) == 2
    assert {event.location for event in events} == {"Church", "MPR"}
    assert all(event.date == "2026-12-24" for event in events)


def test_extra_roles_add_to_existing_and_new_template_roles():
    templates = {
        "test_mass": make_template({"Eucharistic Minister": 3}),
    }
    calendar = make_calendar(
        "2026-12-25",
        "2026-12-25",
        special_events=[
            make_special_entry(
                "2026-12-25",
                "09:00",
                "Christmas Day Mass",
                extra_roles={
                    "Eucharistic Minister": 2,
                    "Cherub Choir": 5,
                },
            )
        ],
    )

    events = build_events(templates, calendar)

    assert events[0].roles == {
        "Eucharistic Minister": 5,
        "Cherub Choir": 5,
    }
    # Building the event must not mutate the shared template.
    assert templates["test_mass"]["roles"] == {"Eucharistic Minister": 3}


def test_events_are_sorted_and_generated_ids_are_unique():
    templates = {"test_mass": make_template()}
    calendar = make_calendar(
        "2026-12-06",
        "2026-12-06",
        recurring_weekly=[
            make_weekly_entry("Sunday", "10:30", "Late Mass"),
            make_weekly_entry("Sunday", "08:30", "Early Mass"),
        ],
        special_events=[
            make_special_entry("2026-12-06", "09:00", "Choir Mass")
        ],
    )

    events = build_events(templates, calendar)

    assert [event.time for event in events] == ["08:30", "09:00", "10:30"]
    event_ids = [event.id for event in events]
    assert len(event_ids) == len(set(event_ids))

def test_recurring_event_skips_configured_date_but_runs_next_week():
    templates = {"test_mass": make_template()}
    calendar = make_calendar(
        "2026-12-24",
        "2026-12-31",
        recurring_weekly=[
            make_weekly_entry(
                "Thursday",
                "17:30",
                "Thursday Daily Mass",
                skip_dates=["2026-12-24"],
            ),
            make_weekly_entry("Thursday", "18:00", "Evening Prayer"),
        ],
    )

    events = build_events(templates, calendar)

    assert [(event.date, event.title) for event in events] == [
        ("2026-12-24", "Evening Prayer"),
        ("2026-12-31", "Thursday Daily Mass"),
        ("2026-12-31", "Evening Prayer"),
    ]


def test_recurring_event_skips_friday_christmas_but_runs_next_friday():
    templates = {"test_mass": make_template()}
    calendar = make_calendar(
        "2026-12-25",
        "2027-01-01",
        recurring_weekly=[
            make_weekly_entry(
                "Friday",
                "08:30",
                "Friday Daily Mass",
                skip_dates=["2026-12-25"],
            ),
        ],
    )

    events = build_events(templates, calendar)

    assert [(event.date, event.title) for event in events] == [
        ("2027-01-01", "Friday Daily Mass"),
    ]
