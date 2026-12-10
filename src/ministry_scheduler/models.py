from dataclasses import dataclass, field


@dataclass
class Minister:
    id: str
    name: str
    qualified_roles: list[str]
    preferred_times: list[str] = field(default_factory=list)
    blackout_dates: list[str] = field(default_factory=list)
    family_id: str | None = None
    guardian_id: str | None = None
    member_ids: list[str] = field(default_factory=list)

    def all_member_ids(self) -> list[str]:
        """Return all individual IDs represented by this record (team or solo)."""
        return self.member_ids if self.member_ids else [self.id]

    def can_serve_role(self, role: str) -> bool:
        """Return True if this minister/team is qualified for the given role."""
        return role in self.qualified_roles

    def is_available_on(self, date_str: str) -> bool:
        """Return True if date_str (YYYY-MM-DD) is not in blackout_dates."""
        return date_str not in self.blackout_dates


@dataclass
class Event:
    id: str
    date: str
    time: str
    title: str
    template_id: str
    location: str = "Church"
    roles: dict[str, int] = field(default_factory=dict)
    auto_schedule: bool = True
    is_major_feast: bool = False

    def timestamp_key(self) -> tuple[str, str]:
        """Return (date, time) for detecting concurrent events."""
        return (self.date, self.time)

    def total_slots(self) -> int:
        """Return total number of ministry slots across all roles."""
        return sum(self.roles.values())


@dataclass
class Assignment:
    event_id: str
    role: str
    slot_number: int
    minister_id: str | None = None


@dataclass
class Schedule:
    quarter_label: str
    events: list[Event] = field(default_factory=list)
    assignments: list[Assignment] = field(default_factory=list)

    def assignments_for_event(self, event_id: str) -> list[Assignment]:
        """Return all slot assignments belonging to a single event."""
        return [a for a in self.assignments if a.event_id == event_id]

    def assigned_member_ids_at(
        self,
        date_str: str,
        time_str: str,
        ministers_by_id: dict[str, Minister],
    ) -> set[str]:
        """Return all individual member IDs already scheduled at (date_str, time_str)."""
        event_ids_at_time = {
            e.id for e in self.events if e.date == date_str and e.time == time_str
        }
        busy_ids: set[str] = set()

        for assignment in self.assignments:
            if assignment.event_id not in event_ids_at_time:
                continue
            if not assignment.minister_id:
                continue
            minister = ministers_by_id.get(assignment.minister_id)
            if minister:
                busy_ids.update(minister.all_member_ids())
            else:
                busy_ids.add(assignment.minister_id)

        return busy_ids

    def assignment_count_for(self, minister_id: str) -> int:
        """Return total slot assignments currently held by minister_id."""
        return sum(1 for a in self.assignments if a.minister_id == minister_id)
