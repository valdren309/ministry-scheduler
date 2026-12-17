from ministry_scheduler.models import Event, Minister
from ministry_scheduler.scheduler import build_schedule


def test_build_schedule_creates_unfilled_assignment_for_each_slot():
    event = Event(
        id="evt-1",
        date="2026-12-06",
        time="08:30",
        title="Sunday Mass",
        template_id="sun_830a_mass",
        roles={"Cantor": 1, "Lector": 2},
    )

    schedule = build_schedule(
        ministers=[],
        events=[event],
        quarter_label="2026-Q4",
    )

    assert schedule.quarter_label == "2026-Q4"
    assert schedule.events == [event]
    assert [
        (assignment.event_id, assignment.role, assignment.slot_number)
        for assignment in schedule.assignments
    ] == [
        ("evt-1", "Cantor", 1),
        ("evt-1", "Lector", 1),
        ("evt-1", "Lector", 2),
    ]
    assert all(assignment.minister_id is None for assignment in schedule.assignments)

def make_event(
    event_id: str,
    time: str,
    roles: dict[str, int],
    *,
    auto_schedule: bool = True,
    location: str = "Church",
) -> Event:
    return Event(
        id=event_id,
        date="2026-12-06",
        time=time,
        title=f"Test service {event_id}",
        template_id="test_template",
        location=location,
        roles=roles,
        auto_schedule=auto_schedule,
    )


def test_scheduler_skips_unqualified_and_blacked_out_ministers():
    event = make_event("evt-1", "08:30", {"Cantor": 1})
    ministers = [
        Minister("m01", "Blocked", ["Cantor"], blackout_dates=["2026-12-06"]),
        Minister("m02", "Unqualified", ["Lector"]),
        Minister("m03", "Available", ["Cantor"]),
    ]

    schedule = build_schedule(ministers, [event], "2026-Q4")

    assert schedule.assignments[0].minister_id == "m03"


def test_scheduler_spreads_assignments_between_equally_qualified_ministers():
    events = [
        make_event("evt-1", "08:30", {"Cantor": 1}),
        make_event("evt-2", "10:30", {"Cantor": 1}),
    ]
    ministers = [
        Minister("m01", "Alex", ["Cantor"]),
        Minister("m02", "Bailey", ["Cantor"]),
    ]

    schedule = build_schedule(ministers, events, "2026-Q4")

    assert [assignment.minister_id for assignment in schedule.assignments] == [
        "m01",
        "m02",
    ]


def test_team_assignment_blocks_member_from_concurrent_event():
    events = [
        make_event("evt-church", "08:30", {"Soundboard": 1}),
        make_event("evt-mpr", "08:30", {"Camera": 1}, location="MPR"),
    ]
    ministers = [
        Minister("m01", "Alex", ["Camera"]),
        Minister("m02", "Bailey", ["Lector"]),
        Minister(
            "team-01",
            "Soundboard Team",
            ["Soundboard"],
            member_ids=["m01", "m02"],
        ),
    ]

    schedule = build_schedule(ministers, events, "2026-Q4")

    assert schedule.assignments[0].minister_id == "team-01"
    assert schedule.assignments[1].minister_id is None


def test_team_assignment_counts_toward_each_members_fairness():
    events = [
        make_event("evt-team", "08:30", {"Team Role": 1}),
        make_event("evt-individual", "10:30", {"Individual Role": 1}),
    ]
    ministers = [
        Minister("m01", "Alex", ["Individual Role"]),
        Minister("m02", "Bailey", ["Individual Role"]),
        Minister("m03", "Casey", ["Individual Role"]),
        Minister(
            "team-01",
            "Alex and Bailey",
            ["Team Role"],
            member_ids=["m01", "m02"],
        ),
    ]

    schedule = build_schedule(ministers, events, "2026-Q4")

    assert schedule.assignments[0].minister_id == "team-01"
    assert schedule.assignments[1].minister_id == "m03"


def test_slot_stays_unfilled_when_no_minister_is_eligible():
    event = make_event("evt-1", "08:30", {"Organist": 1})

    schedule = build_schedule([], [event], "2026-Q4")

    assert len(schedule.assignments) == 1
    assert schedule.assignments[0].minister_id is None


def test_auto_schedule_false_leaves_slot_unfilled():
    event = make_event(
        "evt-manual",
        "08:30",
        {"Cantor": 1},
        auto_schedule=False,
    )
    ministers = [Minister("m01", "Alex", ["Cantor"])]

    schedule = build_schedule(ministers, [event], "2026-Q4")

    assert schedule.assignments[0].minister_id is None

def test_preferred_time_breaks_a_fairness_tie():
    event = make_event("evt-1", "08:30", {"Cantor": 1})
    ministers = [
        Minister("m01", "Alex", ["Cantor"], preferred_times=["10:30"]),
        Minister("m02", "Bailey", ["Cantor"], preferred_times=["08:30"]),
    ]

    schedule = build_schedule(ministers, [event], "2026-Q4")

    assert schedule.assignments[0].minister_id == "m02"


def test_family_member_at_same_event_breaks_a_tie():
    event = make_event(
        "evt-1",
        "08:30",
        {"Lector": 1, "Cantor": 1},
    )
    ministers = [
        Minister(
            "m01", "Alex", ["Lector"],
            preferred_times=["08:30"],
            family_id="family-1",
        ),
        Minister(
            "m02", "Bailey", ["Cantor"],
            preferred_times=["08:30"],
            family_id="family-1",
        ),
        Minister(
            "m03", "Casey", ["Cantor"],
            preferred_times=["08:30"],
        ),
    ]

    schedule = build_schedule(ministers, [event], "2026-Q4")

    assert [assignment.minister_id for assignment in schedule.assignments] == [
        "m01",
        "m02",
    ]
