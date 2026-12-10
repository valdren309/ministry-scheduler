import json
from datetime import date, datetime
from pathlib import Path
from typing import cast

from ministry_scheduler.models import Minister

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
MINISTERS_PATH = DATA_DIR / "ministers.json"
EVENT_TEMPLATE_PATH = DATA_DIR / "event_templates.json"
QUARTER_CALENDAR_PATH = DATA_DIR / "quarter_calendar.json"


def load_json(path: Path) -> object:
    try:
        with path.open(encoding="utf-8") as file:
            data: object = json.load(file)
    except FileNotFoundError as error:
        raise ValueError(f"Could not find {path}") from error
    except OSError as error:
        raise ValueError(f"Could not read {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON in {path}: {error}") from error

    return data

def is_string_list(value: object) -> bool:
    if not isinstance(value, list):
        return False

    for item in value:
        if not isinstance(item, str):
            return False

    return True

def load_ministers(path: Path) -> list[Minister]:
    data = load_json(path)
    if not isinstance(data, list):
        raise TypeError(f"{path} must contain a JSON array")

    ministers: list[Minister] = []
    seen_ids: set[str] = set()

    for index, record in enumerate(data):
        if not isinstance(record, dict):
            raise TypeError(f"{path} entry {index} must be a JSON object")

        minister_id = record.get("id")
        if not isinstance(minister_id, str):
            raise TypeError(f"{path} entry {index}: id must be a string")
        if not minister_id.strip():
            raise ValueError(f"{path} entry {index}: id must not be blank")
        minister_id = minister_id.strip()

        if minister_id in seen_ids:
            raise ValueError(f"{path}: duplicate minister id: {minister_id}")
        seen_ids.add(minister_id)

        name = record.get("name")
        if not isinstance(name, str):
            raise TypeError(f"{path}: minister {minister_id}: name must be a string")
        if not name.strip():
            raise ValueError(f"{path}: minister {minister_id}: name must not be blank")
        name = name.strip()

        qualified_roles = record.get("qualified_roles")
        if not is_string_list(qualified_roles):
            raise TypeError(
                f"{path}: minister {minister_id}: "
                "qualified_roles must be a list of strings"
            )
        qualified_roles = [role.strip() for role in cast(list[str], qualified_roles)]
        if any(not role for role in qualified_roles):
            raise ValueError(f"{path}: minister {minister_id} has a blank qualified role")
        if not qualified_roles:
            raise ValueError(
                f"{path}: minister {minister_id} must have at least one qualified role"
            )

        preferred_times = record.get("preferred_times", [])
        if not is_string_list(preferred_times):
            raise TypeError(
                f"{path}: minister {minister_id}: "
                "preferred_times must be a list of strings"
            )
        preferred_times = [value.strip() for value in cast(list[str], preferred_times)]
        for value in preferred_times:
            if not value:
                raise ValueError(f"{path}: minister {minister_id} has a blank preferred time")
            try:
                parsed_time = datetime.strptime(value, "%H:%M")
            except ValueError as error:
                raise ValueError(
                    f"{path}: minister {minister_id} has invalid preferred time "
                    f"{value!r}; expected HH:MM"
                ) from error
            if parsed_time.strftime("%H:%M") != value:
                raise ValueError(
                    f"{path}: minister {minister_id} has invalid preferred time "
                    f"{value!r}; expected HH:MM"
                )

        blackout_dates = record.get("blackout_dates", [])
        if not is_string_list(blackout_dates):
            raise TypeError(
                f"{path}: minister {minister_id}: "
                "blackout_dates must be a list of strings"
            )
        blackout_dates = [value.strip() for value in cast(list[str], blackout_dates)]
        for value in blackout_dates:
            if not value:
                raise ValueError(f"{path}: minister {minister_id} has a blank blackout date")
            try:
                parsed_date = date.fromisoformat(value)
            except ValueError as error:
                raise ValueError(
                    f"{path}: minister {minister_id} has invalid blackout date "
                    f"{value!r}; expected YYYY-MM-DD"
                ) from error
            if parsed_date.isoformat() != value:
                raise ValueError(
                    f"{path}: minister {minister_id} has invalid blackout date "
                    f"{value!r}; expected YYYY-MM-DD"
                )

        family_id = record.get("family_id")
        if family_id is not None:
            if not isinstance(family_id, str):
                raise TypeError(
                    f"{path}: minister {minister_id}: family_id must be a string or null"
                )
            if not family_id.strip():
                raise ValueError(
                    f"{path}: minister {minister_id}: family_id must not be blank"
                )
            family_id = family_id.strip()

        guardian_id = record.get("guardian_id")
        if guardian_id is not None:
            if not isinstance(guardian_id, str):
                raise TypeError(
                    f"{path}: minister {minister_id}: guardian_id must be a string or null"
                )
            if not guardian_id.strip():
                raise ValueError(
                    f"{path}: minister {minister_id}: guardian_id must not be blank"
                )
            guardian_id = guardian_id.strip()

        member_ids = record.get("member_ids", [])
        if not is_string_list(member_ids):
            raise TypeError(
                f"{path}: minister {minister_id}: member_ids must be a list of strings"
            )
        member_ids = [member_id.strip() for member_id in cast(list[str], member_ids)]
        if any(not member_id for member_id in member_ids):
            raise ValueError(f"{path}: minister {minister_id} has a blank member ID")

        ministers.append(
            Minister(
                id=minister_id,
                name=name,
                qualified_roles=qualified_roles,
                preferred_times=preferred_times,
                blackout_dates=blackout_dates,
                family_id=family_id,
                guardian_id=guardian_id,
                member_ids=member_ids,
            )
        )

    return ministers


def load_event_templates(path: Path) -> dict[str, dict[str, object]]:
    data = load_json(path)

    if not isinstance(data, dict):
        raise TypeError(f"{path} must contain a JSON object")

    if not data:
        raise ValueError(f"{path} must contain at least one event template")

    templates: dict[str, dict[str, object]] = {}

    for raw_template_id, raw_template in data.items():
        if not isinstance(raw_template_id, str):
            raise TypeError(f"{path} template IDs must be strings")
        if not raw_template_id.strip():
            raise ValueError(f"{path} contains a blank template ID")

        template_id = raw_template_id.strip()
        if template_id in templates:
            raise ValueError(
                f"{path} contains duplicate template ID after trimming: {template_id}"
            )

        if not isinstance(raw_template, dict):
            raise TypeError(f"{path}: template {template_id} must be a JSON object")

        name = raw_template.get("name")
        if not isinstance(name, str):
            raise TypeError(f"{path}: template {template_id}: name must be a string")
        if not name.strip():
            raise ValueError(f"{path}: template {template_id}: name must not be blank")

        category = raw_template.get("category")
        if not isinstance(category, str):
            raise TypeError(f"{path}: template {template_id}: category must be a string")
        if not category.strip():
            raise ValueError(f"{path}: template {template_id}: category must not be blank")

        is_major_feast = raw_template.get("is_major_feast")
        if not isinstance(is_major_feast, bool):
            raise TypeError(
                f"{path}: template {template_id}: is_major_feast must be a boolean"
            )

        auto_schedule = raw_template.get("auto_schedule")
        if not isinstance(auto_schedule, bool):
            raise TypeError(
                f"{path}: template {template_id}: auto_schedule must be a boolean"
            )

        raw_roles = raw_template.get("roles")
        if not isinstance(raw_roles, dict):
            raise TypeError(f"{path}: template {template_id}: roles must be a JSON object")

        roles: dict[str, int] = {}
        for raw_role, slot_count in raw_roles.items():
            if not isinstance(raw_role, str):
                raise TypeError(f"{path}: template {template_id}: role names must be strings")
            if not raw_role.strip():
                raise ValueError(f"{path}: template {template_id}: role name must not be blank")

            role = raw_role.strip()
            if role in roles:
                raise ValueError(
                    f"{path}: template {template_id} has duplicate role after trimming: {role}"
                )

            if not isinstance(slot_count, int) or isinstance(slot_count, bool):
                raise TypeError(
                    f"{path}: template {template_id}, role {role}: "
                    "slot count must be an integer"
                )
            if slot_count <= 0:
                raise ValueError(
                    f"{path}: template {template_id}, role {role}: "
                    "slot count must be positive"
                )

            roles[role] = slot_count

        if not roles:
            raise ValueError(f"{path}: template {template_id} must define at least one role")

        templates[template_id] = {
            "name": name.strip(),
            "category": category.strip(),
            "is_major_feast": is_major_feast,
            "auto_schedule": auto_schedule,
            "roles": roles,
        }

    return templates

def load_quarter_calendar(path: Path) -> dict[str, object]:
    data = load_json(path)

    if not isinstance(data, dict):
        raise TypeError(f"{path} must contain a JSON object")

    quarter_label = data.get("quarter_label")
    if not isinstance(quarter_label, str):
        raise TypeError(f"{path}: quarter_label must be a string")
    if not quarter_label.strip():
        raise ValueError(f"{path}: quarter_label must not be blank")
    data["quarter_label"] = quarter_label.strip()

    start_date_text = data.get("start_date")
    if not isinstance(start_date_text, str):
        raise TypeError(f"{path}: start_date must be a string")
    start_date_text = start_date_text.strip()
    if not start_date_text:
        raise ValueError(f"{path}: start_date must not be blank")

    try:
        start_date = date.fromisoformat(start_date_text)
    except ValueError as error:
        raise ValueError(f"{path}: start_date must use YYYY-MM-DD format") from error
    if start_date.isoformat() != start_date_text:
        raise ValueError(f"{path}: start_date must use YYYY-MM-DD format")
    data["start_date"] = start_date_text

    end_date_text = data.get("end_date")
    if not isinstance(end_date_text, str):
        raise TypeError(f"{path}: end_date must be a string")
    end_date_text = end_date_text.strip()
    if not end_date_text:
        raise ValueError(f"{path}: end_date must not be blank")

    try:
        end_date = date.fromisoformat(end_date_text)
    except ValueError as error:
        raise ValueError(f"{path}: end_date must use YYYY-MM-DD format") from error
    if end_date.isoformat() != end_date_text:
        raise ValueError(f"{path}: end_date must use YYYY-MM-DD format")
    data["end_date"] = end_date_text

    if start_date > end_date:
        raise ValueError(f"{path}: start_date must be on or before end_date")

    recurring_weekly = data.get("recurring_weekly")
    if not isinstance(recurring_weekly, list):
        raise TypeError(f"{path}: recurring_weekly must be a JSON array")

    weekdays = {
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday",
    }

    for index, event in enumerate(recurring_weekly):
        context = f"{path}: recurring_weekly entry {index}"

        if not isinstance(event, dict):
            raise TypeError(f"{context} must be a JSON object")

        for field_name in ("day_of_week", "time", "title", "template_id", "location"):
            value = event.get(field_name)
            if not isinstance(value, str):
                raise TypeError(f"{context}: {field_name} must be a string")
            if not value.strip():
                raise ValueError(f"{context}: {field_name} must not be blank")
            event[field_name] = value.strip()

        if event["day_of_week"] not in weekdays:
            raise ValueError(f"{context}: day_of_week must be a full weekday name")

        try:
            parsed_time = datetime.strptime(event["time"], "%H:%M")
        except ValueError as error:
            raise ValueError(f"{context}: time must use HH:MM format") from error
        if parsed_time.strftime("%H:%M") != event["time"]:
            raise ValueError(f"{context}: time must use HH:MM format")

    special_events = data.get("special_events")
    if not isinstance(special_events, list):
        raise TypeError(f"{path}: special_events must be a JSON array")

    for index, event in enumerate(special_events):
        context = f"{path}: special_events entry {index}"

        if not isinstance(event, dict):
            raise TypeError(f"{context} must be a JSON object")

        for field_name in ("date", "time", "title", "template_id", "location"):
            value = event.get(field_name)
            if not isinstance(value, str):
                raise TypeError(f"{context}: {field_name} must be a string")
            if not value.strip():
                raise ValueError(f"{context}: {field_name} must not be blank")
            event[field_name] = value.strip()

        event_date_text = event["date"]
        try:
            event_date = date.fromisoformat(event_date_text)
        except ValueError as error:
            raise ValueError(f"{context}: date must use YYYY-MM-DD format") from error
        if event_date.isoformat() != event_date_text:
            raise ValueError(f"{context}: date must use YYYY-MM-DD format")
        if not start_date <= event_date <= end_date:
            raise ValueError(f"{context}: date must fall within the quarter date range")

        try:
            parsed_time = datetime.strptime(event["time"], "%H:%M")
        except ValueError as error:
            raise ValueError(f"{context}: time must use HH:MM format") from error
        if parsed_time.strftime("%H:%M") != event["time"]:
            raise ValueError(f"{context}: time must use HH:MM format")

        if "extra_roles" in event:
            extra_roles = event["extra_roles"]
            if not isinstance(extra_roles, dict):
                raise TypeError(f"{context}: extra_roles must be a JSON object")

            cleaned_roles: dict[str, int] = {}
            for raw_role, slot_count in extra_roles.items():
                if not isinstance(raw_role, str):
                    raise TypeError(f"{context}: extra role names must be strings")
                if not raw_role.strip():
                    raise ValueError(f"{context}: extra role name must not be blank")

                role = raw_role.strip()
                if role in cleaned_roles:
                    raise ValueError(
                        f"{context}: duplicate extra role after trimming: {role}"
                    )

                if not isinstance(slot_count, int) or isinstance(slot_count, bool):
                    raise TypeError(
                        f"{context}, role {role}: slot count must be an integer"
                    )
                if slot_count <= 0:
                    raise ValueError(
                        f"{context}, role {role}: slot count must be positive"
                    )

                cleaned_roles[role] = slot_count

            event["extra_roles"] = cleaned_roles

    return data

def load_all_data() -> tuple[
    list[Minister],
    dict[str, dict[str, object]],
    dict[str, object],
]:
    ministers = load_ministers(MINISTERS_PATH)
    templates = load_event_templates(EVENT_TEMPLATE_PATH)
    calendar = load_quarter_calendar(QUARTER_CALENDAR_PATH)

    template_ids = set(templates)

    recurring_weekly = cast(
        list[dict[str, object]],
        calendar["recurring_weekly"],
    )
    special_events = cast(
        list[dict[str, object]],
        calendar["special_events"],
    )

    for index, event in enumerate(recurring_weekly):
        template_id = cast(str, event["template_id"])
        if template_id not in template_ids:
            raise ValueError(
                f"quarter_calendar.json recurring_weekly entry {index} "
                f"references unknown template: {template_id}"
            )

    for index, event in enumerate(special_events):
        template_id = cast(str, event["template_id"])
        if template_id not in template_ids:
            raise ValueError(
                f"quarter_calendar.json special_events entry {index} "
                f"references unknown template: {template_id}"
            )

    minister_ids = {minister.id for minister in ministers}
    for minister in ministers:
        if minister.guardian_id is not None and minister.guardian_id not in minister_ids:
            raise ValueError(
                f"Minister {minister.id} references unknown guardian: "
                f"{minister.guardian_id}"
            )

    return ministers, templates, calendar
