from ministry_scheduler.models import Assignment, Event, Minister, Schedule


def test_solo_minister_all_member_ids_includes_own_id():
    minister = Minister(
        id="m01",
        name="Alex Rivera",
        qualified_roles=["Cantor"],
    )

    assert minister.all_member_ids() == ["m01"]


def test_team_minister_all_member_ids_returns_team_members():
    minister = Minister(
        id="team-cantors",
        name="Rivera Duo",
        qualified_roles=["Cantor"],
        member_ids=["m01", "m02"],
    )

    assert minister.all_member_ids() == ["m01", "m02"]


def test_can_serve_role_returns_true_for_qualified_role():
    minister = Minister(
        id="m01",
        name="Alex Rivera",
        qualified_roles=["Cantor"],
    )

    assert minister.can_serve_role("Cantor") is True


def test_is_available_on_returns_false_for_blackout_date():
    minister = Minister(
        id="m01",
        name="Alex Rivera",
        qualified_roles=["Cantor"],
        blackout_dates=["2026-12-25"],
    )

    assert minister.is_available_on("2026-12-25") is False


def test_event_total_slots_sums_role_counts():
    event = Event(
        id="evt-1",
        date="2026-12-06",
        time="08:30",
        title="Sunday Mass",
        template_id="sun_830a_mass",
        roles={"Cantor": 1, "Lector": 2},
    )

    assert event.total_slots() == 3


def test_schedule_assignments_for_event_filters_by_event_id():
    first = Assignment(event_id="evt-1", role="Cantor", slot_number=1, minister_id="m01")
    second = Assignment(event_id="evt-2", role="Lector", slot_number=1, minister_id="m02")
    schedule = Schedule(
        quarter_label="2026-Q4",
        assignments=[first, second],
    )

    assert schedule.assignments_for_event("evt-1") == [Assignment("evt-1", "Cantor", 1, "m01")]


def test_assignment_count_for_counts_exact_minister_id():
    schedule = Schedule(
        quarter_label="2026-Q4",
        assignments=[
            Assignment("evt-1", "Cantor", 1, "m01"),
            Assignment("evt-2", "Lector", 1, "m01"),
            Assignment("evt-3", "Cantor", 1, "m02"),
        ],
    )

    assert schedule.assignment_count_for("m01") == 2

def test_timestamp_key_returns_date_and_time():
    event = Event(
        id="evt-1",
        date="2026-12-06",
        time="08:30",
        title="Sunday Mass",
        template_id="sun_830a_mass",
        roles={"Cantor": 1, "Lector": 2},
    )

    assert event.timestamp_key() == ('2026-12-06', '08:30')

def test_assigned_member_ids_already_scheduled():
    team = Minister(
        id="team-cantors",
        name="Rivera Duo",
        qualified_roles=["Cantor"],
        member_ids=["m01", "m02"],
    )

    schedule = Schedule(
        quarter_label="2026-Q4",
        events=[
            Event(
                "evt-church", "2026-12-06", "08:30",
                "Sunday Mass", "sun_830a_mass", "Church",
                {"Cantor": 1},
            ),
            Event(
                "evt-mpr", "2026-12-06", "08:30",
                "Sunday Mass", "sun_830a_mass", "MPR",
                {"Cantor": 1},
            ),
        ],
        assignments=[
            Assignment("evt-church", "Cantor", 1, "team-cantors"),
            Assignment("evt-mpr", "Cantor", 1, "m03"),
        ],
    )

    ministers_by_id = {"team-cantors": team}

    assert schedule.assigned_member_ids_at(
        "2026-12-06",
        "08:30",
        ministers_by_id,
    ) == {"m01", "m02", "m03"}
