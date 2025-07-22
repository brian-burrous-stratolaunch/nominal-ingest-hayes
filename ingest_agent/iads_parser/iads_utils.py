import datetime
import logging
import pathlib
import typing

import numpy as np
import pandas as pd

from iads_parser.channel_info import IadsChannelInfo
from iads_parser.iadsread import iadsread
from iads_parser.timestamp_utils import NOMINAL_TS, make_time_slices

logger = logging.getLogger(__name__)


def extract_channel_data(
    channels: list[IadsChannelInfo],
    archive_path: pathlib.Path,
    start: datetime.datetime,
    end: datetime.datetime,
) -> pd.DataFrame:
    if not channels:
        return pd.DataFrame()

    channel_names = [channel.name for channel in channels]
    string_channels = [channel_info.name for channel_info in channels if channel_info.type == "ascii"]
    float_channels = [channel_info.name for channel_info in channels if channel_info.type != "ascii"]
    update_rate = max([channel_info.update_rate for channel_info in channels])

    epoch = datetime.datetime(year=start.year - 1, month=12, day=31, tzinfo=start.tzinfo)

    # If some channels would be missing data for the duration of the query, build response
    # column by column and stitch together into a dataframe
    if all([channel_info.start_time <= start for channel_info in channels if channel_info.start_time]):
        logger.debug("All channels have data for full slice... extracting full table")
        raw_data = iadsread(
            archive_path,
            irig_start=start,
            irig_end=end,
            parameters=channel_names,
            output_sample_rate=update_rate,
        )
        df = pd.DataFrame(raw_data, columns=[NOMINAL_TS] + channel_names)
        df.set_index(NOMINAL_TS, inplace=True)
    else:
        logger.debug("Not all channels have data for full slice... extracting channel by channel")
        columns = []
        for channel_name, channel_info in zip(channel_names, channels):
            if (
                channel_info.start_time is None
                or channel_info.end_time is None
                or channel_info.start_time >= end
                or channel_info.end_time <= start
            ):
                continue
            else:
                read_start = max(channel_info.start_time, start)
                read_end = min(channel_info.end_time, end)

                logger.debug("Getting data for channel %s %d/%d", channel_name, len(columns) + 1, len(channel_names))
                raw_data = iadsread(
                    archive_path,
                    irig_start=read_start,
                    irig_end=read_end,
                    parameters=[channel_name],
                    output_sample_rate=update_rate,
                )
                if raw_data:
                    try:
                        index, values = zip(*raw_data)
                        columns.append(pd.Series(values, index=index, name=channel_name))
                    except Exception:
                        logger.exception("Failed to unpack raw data for channel %s", channel_name)
                else:
                    continue

        df = pd.concat(columns, axis=1, sort=True, join="outer", copy=True)
        df.index.rename(NOMINAL_TS, inplace=True)

    # Handle the case of ignored channels for this timeslice
    string_channels = [channel for channel in string_channels if channel in df.columns]
    float_channels = [channel for channel in float_channels if channel in df.columns]

    # Convert string columns to strings, making sure that missing entries are stored asAdd commentMore actions
    # None rather than nan, as when we convert to string, it will consider
    # the value as the string "nan".
    df[string_channels] = df[string_channels].replace(np.nan, None)
    for col in string_channels:
        df[col] = df[col].apply(lambda x: None if x is None else str(x))

    # Cast all other columns to floating point
    df[float_channels] = df[float_channels].astype(float)

    # NOTE: not using inplace=True as this causes performance warnings
    df = df.reset_index()
    df[NOMINAL_TS] = ((df[NOMINAL_TS] + epoch.timestamp()) * 1e9).astype(int)

    return df


def extract_channel_slices(
    channels: list[IadsChannelInfo], points_per_slice: int
) -> list[tuple[datetime.datetime, datetime.datetime]]:
    try:
        if not channels:
            logger.error("No channels")
            return []

        # data is returned at the rate of the fastest channel in the group, so we must be pessimistic about
        # number of points per returned slice
        points_per_second = max([channel_info.update_rate for channel_info in channels]) * len(channels)
        earliest_start = min([channel_info.start_time for channel_info in channels if channel_info.start_time])
        latest_end = max([channel_info.end_time for channel_info in channels if channel_info.end_time])

        if latest_end <= earliest_start:
            logger.error("Latest end <= earliest start!")
            return []

        return make_time_slices(earliest_start, latest_end, points_per_second, points_per_slice)
    except Exception:
        logger.exception("Failed to extract slices")
        return []


def extract_batches_by_channel(
    df: pd.DataFrame, timestamp_column: str = NOMINAL_TS, batch_size: int = 50_000
) -> typing.Generator[tuple[str, pd.DataFrame], None, None]:
    if timestamp_column not in df.columns:
        raise ValueError(f"Timestamp column '{timestamp_column}' not found in DataFrame.")

    # Iterate through each column except the timestamp column itself
    for col_name in df.columns:
        if col_name == timestamp_column:
            continue

        # 1. Select the current data column and the timestamp column
        # 2. Filter out rows where EITHER the current data column OR the timestamp column is null
        #    This ensures we only process pairs where both value and timestamp are valid.
        filtered_df = df[df[col_name].notna() & df[timestamp_column].notna()][[col_name, timestamp_column]]

        # If no non-null pairs exist for this column after filtering, skip it
        num_rows_filtered = filtered_df.shape[0]
        if num_rows_filtered == 0:
            continue

        # Iterate through the filtered_df in batches using slicing
        for offset in range(0, num_rows_filtered, batch_size):
            df_batch_slice = filtered_df.iloc[offset : offset + batch_size]
            if df_batch_slice.empty:
                continue

            yield col_name, df_batch_slice


def extract_nominal_batches_by_channel(
    df: pd.DataFrame, timestamp_column: str = NOMINAL_TS, batch_size: int = 50_000
) -> typing.Generator[list[dict[str, typing.Any]], None, None]:
    batches = []
    batch_points = 0

    for col_name, col_slice in extract_batches_by_channel(df, timestamp_column=timestamp_column, batch_size=batch_size):
        values = col_slice[col_name].to_list()
        timestamps = (
            col_slice[timestamp_column].apply(lambda t: {"seconds": int(t / 1e9), "nanos": int(t % 1e9)}).to_list()
        )

        if col_slice[col_name].dtype == object:
            dtype = "strings"
        elif col_slice[col_name].dtype == int:
            dtype = "ints"
        elif col_slice[col_name].dtype == float:
            dtype = "doubles"
        else:
            logger.error("Unknown datatype for column %s: %s", col_name, col_slice[col_name].dtype)
            continue

        idx = 0
        while idx < len(values):
            read_length = min(len(values) - idx, batch_size - batch_points)
            batches.append(
                {
                    "channel": col_name,
                    "timestamps": timestamps[idx : idx + read_length],
                    "tags": {},
                    "values": {"type": dtype, dtype: values[idx : idx + read_length]},
                }
            )
            batch_points += read_length
            idx += read_length

            if batch_points >= batch_size:
                yield batches
                batches = []
                batch_points = 0

    if batches:
        yield batches
