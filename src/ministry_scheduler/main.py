from ministry_scheduler.calendar_builder import build_events
from ministry_scheduler.exporter import format_schedule
from ministry_scheduler.loader import load_all_data
from ministry_scheduler.scheduler import build_schedule


def main() -> None:
    ministers, templates, calendar = load_all_data()

    quarter_label = calendar["quarter_label"]
    if not isinstance(quarter_label, str):
        raise TypeError("calendar quarter_label must be a string")

    events = build_events(templates, calendar)
    schedule = build_schedule(ministers, events, quarter_label)
    report = format_schedule(schedule, ministers)

    print(report)


if __name__ == "__main__":
    main()
