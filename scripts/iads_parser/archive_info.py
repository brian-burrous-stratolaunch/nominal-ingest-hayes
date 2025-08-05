from __future__ import annotations

import dataclasses
import datetime
import pathlib

from typing_extensions import Self

from iads_parser.iadsread import iadsread
from iads_parser.timestamp_utils import timestamp_from_irig


@dataclasses.dataclass(frozen=True)
class IadsArchiveInfo:
    start_time: datetime.datetime
    stop_time: datetime.datetime
    data_dir: pathlib.Path
    flight: str
    test: str
    tail: str

    @classmethod
    def from_archive_info(cls, source_path: pathlib.Path) -> Self:
        headers, items = iadsread(source_path, archive_info=True)
        archive_info = {header: item for header, item in zip(headers, items)}

        date = datetime.datetime.strptime(archive_info["Date"], "%m/%d/%y")
        return cls(
            start_time=timestamp_from_irig(date.year, archive_info["StartTime"]),
            stop_time=timestamp_from_irig(date.year, archive_info["StopTime"]),
            data_dir=pathlib.Path(archive_info["DataDir"]),
            flight=archive_info["Flight"],
            test=archive_info["Test"],
            tail=archive_info["Tail"],
        )
