from ministry_scheduler.models import Minister, Schedule


def format_schedule(schedule: Schedule, ministers: list[Minister]) -> str:
    lines = [f"Schedule: {schedule.quarter_label}"]
    minister_lookup = {minister.id: minister for minister in ministers}

    for event in schedule.events:
        lines.append(f"{event.title}, {event.date}, {event.time}")

        for assignment in schedule.assignments_for_event(event.id):
            if assignment.minister_id is None:
                minister_name = "UNFILLED"
            else:
                minister_name = minister_lookup[assignment.minister_id].name

            lines.append(
                f"  {assignment.role} slot {assignment.slot_number}: {minister_name}"
            )

    return "\n".join(lines)
