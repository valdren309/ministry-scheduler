from ministry_scheduler.exporter import format_schedule
from ministry_scheduler.models import Assignment, Event, Minister, Schedule


def test_format_schedule_shows_event_and_assigned_minister():
    event = Event(
        id="evt-1",
        date="2026-12-06",
        time="08:30",
        title="Sunday Mass",
        template_id="sun_830a_mass",
        roles={"Cantor": 1},
    )
    schedule = Schedule(
        quarter_label="2026-Q4",
        events=[event],
        assignments=[
            Assignment("evt-1", "Cantor", 1, "m01"),
        ],
    )
    minister = Minister("m01", "Alex Rivera", ["Cantor"])

    result = format_schedule(schedule, [minister])

    assert result == (
        "Schedule: 2026-Q4\n"
        "Sunday Mass, 2026-12-06, 08:30\n"
        "  Cantor slot 1: Alex Rivera"
    )


def test_format_schedule_marks_unfilled_slot():
    event = Event(
        id="evt-1",
        date="2026-12-06",
        time="08:30",
        title="Sunday Mass",
        template_id="sun_830a_mass",
        roles={"Lector": 1},
    )
    schedule = Schedule(
        quarter_label="2026-Q4",
        events=[event],
        assignments=[
            Assignment("evt-1", "Lector", 1, None),
        ],
    )

    result = format_schedule(schedule, [])

    assert "Lector slot 1: UNFILLED" in result
