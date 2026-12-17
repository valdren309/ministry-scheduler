from ministry_scheduler.models import Assignment, Event, Minister, Schedule


def build_schedule(
    ministers: list[Minister],
    events: list[Event],
    quarter_label: str,
) -> Schedule:
    assignments: list[Assignment] = []

    for event in events:
        for role, slot_count in event.roles.items():
            for slot_number in range(1, slot_count + 1):
                assignments.append(
                    Assignment(
                        event_id=event.id,
                        role=role,
                        slot_number=slot_number,
                    )
                )

    current_schedule = Schedule(
        quarter_label=quarter_label,
        events=events,
        assignments=assignments,
    )

    event_lookup = _events_by_id(events)
    minister_lookup = _ministers_by_id(ministers)

    assignment_counts = {
        member_id: 0
        for minister in ministers
        for member_id in minister.all_member_ids()
    }

    for assignment in current_schedule.assignments:
        current_event = event_lookup[assignment.event_id]
        if not current_event.auto_schedule:
            continue
        eligible_list = _eligible_ministers(
            ministers,
            current_event,
            assignment,
            current_schedule,
            minister_lookup,
        )

        if not eligible_list:
            continue

        chosen = min(
            eligible_list,
            key=lambda minister: _selection_score(
                minister,
                current_event,
                assignment_counts,
                current_schedule,
                minister_lookup,
            ),
        )
        assignment.minister_id = chosen.id

        for member_id in chosen.all_member_ids():
            assignment_counts[member_id] += 1

    return current_schedule

def _events_by_id(events: list[Event]) -> dict[str, Event]:
    lookup: dict[str, Event] = {}
    for event in events:
        lookup[event.id] = event
    return lookup


def _ministers_by_id(ministers: list[Minister]) -> dict[str, Minister]:
    lookup: dict[str, Minister] = {}
    for minister in ministers:
        lookup[minister.id] = minister
    return lookup

def _eligible_ministers(
    ministers: list[Minister],
    event: Event,
    assignment: Assignment,
    current_schedule: Schedule,
    minister_lookup: dict[str, Minister],
) -> list[Minister]:
    busy_member_ids = current_schedule.assigned_member_ids_at(
        event.date,
        event.time,
        minister_lookup,
    )

    eligible: list[Minister] = []
    for minister in ministers:
        if not minister.can_serve_role(assignment.role):
            continue
        if not minister.is_available_on(event.date):
            continue
        if not set(minister.all_member_ids()).isdisjoint(busy_member_ids):
            continue

        eligible.append(minister)

    return eligible

def _fairness_score(
    minister: Minister,
    assignment_counts: dict[str, int],
) -> float:
    member_ids = minister.all_member_ids()
    total = sum(assignment_counts.get(member_id, 0) for member_id in member_ids)
    return total / len(member_ids)

def _selection_score(
        minister: Minister,
        event: Event,
        assignment_counts: dict[str, int],
        current_schedule: Schedule,
        minister_lookup: dict[str, Minister],
    ) -> tuple[float, int, int, str]:
        fairness = _fairness_score(minister, assignment_counts)
        preferred_time_penalty = (
            0 if event.time in minister.preferred_times else 1
        )
        family_penalty = _family_penalty(
            minister,
            event,
            current_schedule,
            minister_lookup,
        )

        return (
            fairness,
            preferred_time_penalty,
            family_penalty,
            minister.id,
        )

def _family_penalty(
    minister: Minister,
    event: Event,
    current_schedule: Schedule,
    minister_lookup: dict[str, Minister],
) -> int:
    if minister.family_id is None:
        return 1

    for assignment in current_schedule.assignments_for_event(event.id):
        if assignment.minister_id is None:
            continue

        assigned = minister_lookup.get(assignment.minister_id)
        if (
            assigned is not None
            and assigned.id != minister.id
            and assigned.family_id == minister.family_id
        ):
            return 0

    return 1
