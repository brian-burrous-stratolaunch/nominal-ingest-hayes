from __future__ import annotations

import datetime
import re

NOMINAL_TS = "__nominal_ts__"

def timestamp_from_irig(year: int, irig_str: str) -> datetime.datetime:
    match = re.search(r"^(\d+):(\d+):(\d+):([\d\.]+)$", irig_str)
    if match is None:
        raise ValueError(f"Could not parse irig timestamp {irig_str}")

    days = int(match.group(1))
    hours = int(match.group(2))
    minutes = int(match.group(3))
    seconds = float(match.group(4))

    return datetime.datetime(
        year=year,
        month=1,
        day=1,
        tzinfo=datetime.timezone.utc,
    ) + datetime.timedelta(days=days - 1, hours=hours, minutes=minutes, seconds=seconds)


def irig_from_timestamp(timestamp: datetime.datetime) -> str:
    base_date = datetime.datetime(timestamp.year, 1, 1, tzinfo=timestamp.tzinfo)
    offset = timestamp - base_date

    days = offset.days + 1

    parts = [
        str(days).rjust(3, "0"),
        str(timestamp.hour).rjust(2, "0"),
        str(timestamp.minute).rjust(2, "0"),
        str(timestamp.second).rjust(2, "0"),
    ]
    frac = str(round(timestamp.microsecond / 1000)).rjust(3, "0")

    return f"{':'.join(parts)}.{frac}"


def make_time_slices(
    start_time: datetime.datetime,
    end_time: datetime.datetime,
    points_per_second: float,
    points_per_slice: int,
) -> list[tuple[datetime.datetime, datetime.datetime]]:
    slices = []
    curr_time = start_time
    slice_duration = datetime.timedelta(seconds=float(points_per_slice) / points_per_second)
    while curr_time < end_time:
        slices.append((curr_time, min(end_time, curr_time + slice_duration)))
        curr_time += slice_duration
    return slices
