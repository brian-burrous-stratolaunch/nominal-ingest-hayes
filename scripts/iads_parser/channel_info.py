from __future__ import annotations

import dataclasses
import datetime
import pathlib

from typing_extensions import Self

from iads_parser.iadsread import iadsread
from iads_parser.timestamp_utils import timestamp_from_irig


@dataclasses.dataclass(frozen=True)
class IadsChannelInfo:
    name: str
    type: str
    group: str
    subgroup: str

    short_name: str
    long_name: str
    unit: str
    source_type: str
    expression: str
    update_rate: float

    start_time: datetime.datetime | None
    end_time: datetime.datetime | None

    @classmethod
    def from_archive_info(cls, source_path: pathlib.Path, param_name: str, year: int) -> Self:
        headers, items = iadsread(source_path, parameters=[param_name], query=True)
        param_info = {header: item for header, item in zip(headers, items)}

        raw_start = param_info["StartTime"]
        start_time = timestamp_from_irig(year, raw_start) if raw_start else None

        raw_end = param_info["StopTime"]
        end_time = timestamp_from_irig(year, raw_end) if raw_end else None

        return cls(
            name=param_info["Parameter"],
            type=param_info["ParamType"],
            group=param_info["ParamGroup"],
            subgroup=param_info["ParamSubGroup"],
            short_name=param_info["ShortName"],
            long_name=param_info["LongName"],
            unit=param_info["Units"],
            source_type=param_info["DataSourceType"],
            expression=param_info["DataSourceArguement"],
            update_rate=param_info["UpdateRate"],
            start_time=start_time,
            end_time=end_time,
        )