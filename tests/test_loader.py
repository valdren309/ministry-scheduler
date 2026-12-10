import json

import pytest

from ministry_scheduler import loader
from ministry_scheduler.models import Minister


def write_json(tmp_path, filename, data):
    path = tmp_path / filename
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def valid_template_data():
    return {
        "test_mass": {
            "name": "Test Mass",
            "category": "weekend_mass",
            "is_major_feast": False,
            "auto_schedule": True,
            "roles": {"Cantor": 1},
        }
    }


def valid_calendar_data(template_id="test_mass"):
    return {
        "quarter_label": "2026-Q4",
        "start_date": "2026-12-01",
        "end_date": "2026-12-31",
        "recurring_weekly": [
            {
                "day_of_week": "Sunday",
                "time": "08:30",
                "title": "Sunday Mass",
                "template_id": template_id,
                "location": "Church",
            }
        ],
        "special_events": [],
    }


def test_load_json_reads_json(tmp_path):
    path = write_json(tmp_path, "sample.json", {"answer": 42})

    assert loader.load_json(path) == {"answer": 42}


def test_load_json_rejects_malformed_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid JSON"):
        loader.load_json(path)


def test_load_ministers_trims_strings_and_defaults_optional_fields(tmp_path):
    path = write_json(
        tmp_path,
        "ministers.json",
        [
            {
                "id": " m01 ",
                "name": " Alex Rivera ",
                "qualified_roles": [" Cantor "],
            }
        ],
    )

    ministers = loader.load_ministers(path)

    assert ministers == [
        Minister(
            id="m01",
            name="Alex Rivera",
            qualified_roles=["Cantor"],
        )
    ]


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("preferred_times", ["25:00"]),
        ("blackout_dates", ["2026-02-30"]),
    ],
)
def test_load_ministers_rejects_invalid_availability_values(
    tmp_path, field, bad_value
):
    minister = {
        "id": "m01",
        "name": "Alex Rivera",
        "qualified_roles": ["Cantor"],
        field: bad_value,
    }
    path = write_json(tmp_path, "ministers.json", [minister])

    with pytest.raises(ValueError):
        loader.load_ministers(path)


def test_load_ministers_rejects_duplicate_ids(tmp_path):
    minister = {
        "id": "m01",
        "name": "Alex Rivera",
        "qualified_roles": ["Cantor"],
    }
    path = write_json(tmp_path, "ministers.json", [minister, minister])

    with pytest.raises(ValueError, match="duplicate minister id"):
        loader.load_ministers(path)


def test_load_event_templates_trims_text_and_role_names(tmp_path):
    templates = {
        "test_mass": {
            "name": " Test Mass ",
            "category": " weekend_mass ",
            "is_major_feast": False,
            "auto_schedule": True,
            "roles": {" Cantor ": 1},
        }
    }
    path = write_json(tmp_path, "event_templates.json", templates)

    loaded = loader.load_event_templates(path)

    assert loaded["test_mass"]["name"] == "Test Mass"
    assert loaded["test_mass"]["category"] == "weekend_mass"
    assert loaded["test_mass"]["roles"] == {"Cantor": 1}


def test_load_event_templates_rejects_boolean_slot_count(tmp_path):
    templates = valid_template_data()
    templates["test_mass"]["roles"]["Cantor"] = True
    path = write_json(tmp_path, "event_templates.json", templates)

    with pytest.raises(TypeError, match="slot count must be an integer"):
        loader.load_event_templates(path)


def test_load_quarter_calendar_accepts_midnight_and_extra_roles(tmp_path):
    calendar = valid_calendar_data()
    calendar["special_events"] = [
        {
            "date": "2026-12-25",
            "time": "00:00",
            "title": "Midnight Mass",
            "template_id": "test_mass",
            "location": "Church",
            "extra_roles": {" Eucharistic Minister ": 2},
        }
    ]
    path = write_json(tmp_path, "quarter_calendar.json", calendar)

    loaded = loader.load_quarter_calendar(path)

    assert loaded["special_events"][0]["time"] == "00:00"
    assert loaded["special_events"][0]["extra_roles"] == {
        "Eucharistic Minister": 2
    }


def test_load_quarter_calendar_rejects_event_outside_quarter(tmp_path):
    calendar = valid_calendar_data()
    calendar["special_events"] = [
        {
            "date": "2027-01-01",
            "time": "09:00",
            "title": "New Year's Mass",
            "template_id": "test_mass",
            "location": "Church",
        }
    ]
    path = write_json(tmp_path, "quarter_calendar.json", calendar)

    with pytest.raises(ValueError, match="within the quarter"):
        loader.load_quarter_calendar(path)


def test_load_all_data_rejects_unknown_template(tmp_path, monkeypatch):
    ministers_path = write_json(tmp_path, "ministers.json", [])
    templates_path = write_json(
        tmp_path, "event_templates.json", valid_template_data()
    )
    calendar_path = write_json(
        tmp_path, "quarter_calendar.json", valid_calendar_data("missing_template")
    )

    monkeypatch.setattr(loader, "MINISTERS_PATH", ministers_path)
    monkeypatch.setattr(loader, "EVENT_TEMPLATE_PATH", templates_path)
    monkeypatch.setattr(loader, "QUARTER_CALENDAR_PATH", calendar_path)

    with pytest.raises(ValueError, match="unknown template"):
        loader.load_all_data()


def test_load_all_data_rejects_unknown_guardian(tmp_path, monkeypatch):
    ministers_path = write_json(
        tmp_path,
        "ministers.json",
        [
            {
                "id": "m01",
                "name": "Alex Rivera",
                "qualified_roles": ["Cantor"],
                "guardian_id": "missing_guardian",
            }
        ],
    )
    templates_path = write_json(
        tmp_path, "event_templates.json", valid_template_data()
    )
    calendar = valid_calendar_data()
    calendar["recurring_weekly"] = []
    calendar_path = write_json(tmp_path, "quarter_calendar.json", calendar)

    monkeypatch.setattr(loader, "MINISTERS_PATH", ministers_path)
    monkeypatch.setattr(loader, "EVENT_TEMPLATE_PATH", templates_path)
    monkeypatch.setattr(loader, "QUARTER_CALENDAR_PATH", calendar_path)

    with pytest.raises(ValueError, match="unknown guardian"):
        loader.load_all_data()
