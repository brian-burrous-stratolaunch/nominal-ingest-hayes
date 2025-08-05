from __future__ import annotations

import concurrent.futures
import gzip
import json
import logging
import multiprocessing
import pathlib
import time
import typing
from types import TracebackType
from datetime import datetime, timedelta

import nominal
import requests
import typing_extensions

from iads_parser.channel_info import IadsChannelInfo
from iads_parser.iads_utils import (
    extract_channel_data,
    extract_channel_slices,
    extract_nominal_batches_by_channel,
)
from iads_parser.scanner import IadsArchiveScanner
from iads_parser.timestamp_utils import NOMINAL_TS

logger = logging.getLogger(__name__)


def _gzip_compress(data, level=3):
    """Compress JSON data using gzip"""
    json_str = json.dumps(data)
    return gzip.compress(json_str.encode("utf-8"), compresslevel=level)


class StopReading:
    """Sentinel value to indicate that reading from a queue should stop"""


class SharedCounter:
    def __init__(self, manager: multiprocessing.managers.SyncManager):
        self.val = manager.Value("i", 0)
        self.lock = manager.Lock()

    def increment(self, amount: int = 1):
        with self.lock:
            self.val.value += amount

    def value(self):
        with self.lock:
            return self.val.value


class IadsExtractor:
    def __init__(
        self,
        archive_path: pathlib.Path,
        client: nominal.NominalClient,
        timestamp_column: str = NOMINAL_TS,
        compression_level: int = 6,
        num_upload_retries: int = 3,
        num_extract_workers: int = 8,
        num_encode_workers: int = 16,
        num_upload_workers: int = 32,
        extract_batch_size: int = 1_000_000,
        upload_batch_size: int = 50_000,
        encode_queue_size: int = 64,
        upload_queue_size: int = 2048,
    ):
        self.archive_path = archive_path
        self.client = client

        self._timestamp_column = timestamp_column
        self._compression_level = compression_level
        self._num_upload_retries = num_upload_retries

        self._num_extract_workers = num_extract_workers
        self._num_encode_workers = num_encode_workers
        self._num_upload_workers = num_upload_workers

        self._extract_batch_size = extract_batch_size
        self._upload_batch_size = upload_batch_size

        self._encode_queue_size = encode_queue_size
        self._upload_queue_size = upload_queue_size

        self._extract_pool = None
        self._encode_pool = None
        self._upload_pool = None

        self._manager = None
        self._encode_queue = None
        self._upload_queue = None

        self._points_extracted_ctr = None
        self._points_encoded_ctr = None
        self._bytes_uploaded_ctr = None

    def __enter__(self) -> typing_extensions.Self:
        self._extract_pool = concurrent.futures.ProcessPoolExecutor(max_workers=self._num_extract_workers)
        self._encode_pool = concurrent.futures.ProcessPoolExecutor(max_workers=self._num_encode_workers)
        self._upload_pool = concurrent.futures.ThreadPoolExecutor(max_workers=self._num_upload_workers)

        self._manager = multiprocessing.Manager()
        self._encode_queue = self._manager.Queue(maxsize=self._encode_queue_size)
        self._upload_queue = self._manager.Queue(maxsize=self._upload_queue_size)

        self._points_extracted_ctr = SharedCounter(self._manager)
        self._points_encoded_ctr = SharedCounter(self._manager)
        self._bytes_uploaded_ctr = SharedCounter(self._manager)

        return self

    def __exit__(
        self,
        exc_type: typing.Type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._extract_pool.shutdown(wait=False)
        self._extract_pool = None

        self._encode_pool.shutdown(wait=False)
        self._encode_pool = None

        self._upload_pool.shutdown(wait=False)
        self._upload_pool = None

        self._points_extracted_ctr = None
        self._points_encoded_ctr = None
        self._bytes_uploaded_ctr = None

        self._encode_queue = None
        self._upload_queue = None

        self._manager.shutdown()
        self._manager = None

    def _print_stream_progress(self, start_time: float) -> None:
        points_read = self._points_extracted_ctr.value()
        points_encoded = self._points_encoded_ctr.value()
        bytes_uploaded = self._bytes_uploaded_ctr.value()
        time_elapsed = time.time() - start_time
        logger.info(
            "Time elapsed: %f seconds; points read: %f (%f/s); points encoded %f (%f/s), MB uploaded %f (%f MB/s)",
            time_elapsed,
            points_read,
            points_read / time_elapsed,
            points_encoded,
            points_encoded / time_elapsed,
            bytes_uploaded * 1e-6,
            bytes_uploaded * 1e-6 / time_elapsed,
        )

    def stream_to_nominal(self, dataset_rid: str, start_time: datetime | None = None) -> None:
        # Number of workers to use when processing column metadata
        scanner = IadsArchiveScanner(self.archive_path, self._num_extract_workers)
        
        if start_time is not None:
            archive_start = scanner.archive_info().start_time
            archive_end = scanner.archive_info().stop_time
            self._archive_start = archive_start
            self._archive_end = archive_end
            self._archive_duration = archive_end - archive_start
            # Make both datetimes naive before subtraction
            naive_start = start_time.replace(tzinfo=None)
            naive_archive = archive_start.replace(tzinfo=None)
            self._start_offset = naive_start - naive_archive
        else:
            self._start_offset = None

        total_points = sum(
            [
                channel.update_rate * (channel.end_time - channel.start_time).total_seconds()
                for channel in scanner.channels().values()
            ]
        )

        if start_time is not None:
            logger.info("Extracting an estimated %d points from %s (start time: %s)", total_points, self.archive_path, start_time)
        else:
            logger.info("Extracting an estimated %d points from %s", total_points, self.archive_path)

        # Target 10+ seconds of data per read group
        groups = scanner._channel_read_groups(self._extract_batch_size / 10.0)
        groups = sorted(groups, key=lambda tup: tup[0] * len(tup[1]), reverse=True)

        extraction_start_time = time.time()

        # Prime read pool
        logger.info("Starting read tasks with %d read groups and %d workers", len(groups), self._num_extract_workers)
        read_futures = []
        for _, read_group in groups:
            if (self._start_offset is not None):
                reader = _ExtractWorker(
                    self.archive_path,
                    batch_size=self._extract_batch_size,
                    start=self._start_offset,
                    output_queue=self._encode_queue,
                    ctr=self._points_extracted_ctr,
                )
            else:
                reader = _ExtractWorker(
                    self.archive_path,
                    batch_size=self._extract_batch_size,
                    output_queue=self._encode_queue,
                    ctr=self._points_extracted_ctr,
                )
            nodes = [scanner.channels()[channel_name] for channel_name in read_group]
            # future = self._extract_pool.submit(self._extract_batches, nodes)
            future = self._extract_pool.submit(reader.extract, nodes)
            read_futures.append(future)

        # Prime encode pool
        logger.info("Starting %d encode workers", self._num_encode_workers)
        encode_futures = []
        for _ in range(self._num_encode_workers):
            worker = _EncodeWorker(
                self._encode_queue,
                self._upload_queue,
                self._timestamp_column,
                self._upload_batch_size,
                self._compression_level,
                self._points_encoded_ctr,
            )
            encode_futures.append(self._encode_pool.submit(worker.encode, dataset_rid))

        # Prime upload pool
        logger.info("Starting %d upload workers", self._num_upload_workers)
        upload_futures = []
        for _ in range(self._num_upload_workers):
            worker = _UploadWorker(
                self.client._clients.auth_header,
                self.client._clients.storage_writer._uris[0],
                self._upload_queue,
                self._num_upload_retries,
                self._bytes_uploaded_ctr,
            )
            upload_futures.append(self._upload_pool.submit(worker.upload))

        for idx, read_future in enumerate(concurrent.futures.as_completed(read_futures)):
            logger.info("Completed %d / %d read tasks", idx + 1, len(read_futures))

            ex = read_future.exception()
            if ex is not None:
                logger.error("Failed to read from IADS", exc_info=ex)
                continue

            self._print_stream_progress(extraction_start_time)

        for _ in range(self._num_encode_workers):
            self._encode_queue.put(StopReading())

        for idx, encode_future in enumerate(concurrent.futures.as_completed(encode_futures)):
            ex = encode_future.exception()
            if ex is None:
                logger.info("Exited encode thread %d/%d", idx + 1, self._num_encode_workers)
            else:
                logger.error("Encoding thread exited with exception", exc_info=ex)

        self._print_stream_progress(extraction_start_time)

        for _ in range(self._num_upload_workers):
            self._upload_queue.put(StopReading())

        for idx, upload_future in enumerate(concurrent.futures.as_completed(upload_futures)):
            ex = upload_future.exception()
            if ex is None:
                logger.info("Exited upload thread %d/%d", idx + 1, self._num_upload_workers)
            else:
                logger.error("Uploading thread exited with exception", exc_info=ex)

        self._print_stream_progress(extraction_start_time)


class _ExtractWorker:
    def __init__(self, archive_path: pathlib.Path, batch_size: int, start: datetime, output_queue, ctr: SharedCounter):
        self.archive_path = archive_path
        self.batch_size = batch_size
        self.start = start
        self.output_queue = output_queue
        self.ctr = ctr

    def extract(self, channels: list[IadsChannelInfo]):
        read_slices = extract_channel_slices(channels, points_per_slice=self.batch_size)
        point_estimate = sum(
            [chan.update_rate * (chan.end_time - chan.start_time).total_seconds() for chan in channels]
        )

        logger.info(
            "Starting to extract batch with %d columns split across %d slices (~%d points)",
            len(channels),
            len(read_slices),
            point_estimate,
        )
        points_extracted = 0
        extract_total_time = 0
        enqueue_total_time = 0
        extract_total_start_time = time.time()
        for idx, bounds in enumerate(read_slices):
            start, end = bounds
            logger.debug(
                "Starting to extract %fs of data for %d channels (%d points) [%d/%d]",
                (end - start).total_seconds(),
                len(channels),
                self.batch_size,
                idx + 1,
                len(read_slices),
            )

            try:
                extract_start_time = time.time()
                df = extract_channel_data(channels, self.archive_path, start, end)
                if self.start is not None and '__nominal_ts__' in df.columns:
                    # self.start should be a timedelta
                    offset_ns = int(self.start.total_seconds() * 1e9)
                    df['__nominal_ts__'] = df['__nominal_ts__'] + offset_ns
                extract_end_time = time.time()
                extract_diff = extract_end_time - extract_start_time

                num_points = df.shape[0] * (df.shape[1] - 1)
                logger.info(
                    "Read %d points in %fs for %d channels [%d/%d]",
                    num_points,
                    extract_diff,
                    len(channels),
                    idx + 1,
                    len(read_slices),
                )

                enqueue_start_time = time.time()
                self.output_queue.put(df)
                enqueue_end_time = time.time()
                enqueue_diff = enqueue_end_time - enqueue_start_time
                if enqueue_diff > 1:
                    logger.warning(
                        "Waited %fs to put %d points from %d channels in encoding queue [%d/%d]",
                        enqueue_diff,
                        num_points,
                        len(channels),
                        idx + 1,
                        len(read_slices),
                    )

                points_extracted += num_points
                extract_total_time += extract_diff
                enqueue_total_time += enqueue_diff
                self.ctr.increment(num_points)

            except Exception:
                logger.exception("Failed to extract read slice from %s to %s", start, end)

        extract_total_end_time = time.time()
        extract_total_diff = extract_total_end_time - extract_total_start_time
        logger.info(
            "Spent %fs extracting batch of %d columns and %d points (%fs extracting, %fs enqueueing, %fs rest)",
            extract_total_diff,
            len(channels),
            points_extracted,
            extract_total_time,
            enqueue_total_time,
            extract_total_diff - extract_total_time - enqueue_total_time,
        )


class _EncodeWorker:
    def __init__(
        self,
        input_queue,
        output_queue,
        timestamp_column: str,
        batch_size: int,
        compression_level: int,
        ctr: SharedCounter,
    ):
        self.input_queue = input_queue
        self.output_queue = output_queue
        self.timestamp_column = timestamp_column
        self.batch_size = batch_size
        self.compression_level = compression_level
        self.ctr = ctr

    def encode(
        self,
        data_source_rid: str,
    ) -> None:
        """Worker thread to do the following:

        - Fetch a dataframe from read the queue
        - Convert the dataframe into a sequence of gzip-encoded batches of data
        for use with the Nominal streaming API
        - Deposit encoded chunks into an output queue to be sent over the wire by a different process
        """
        while True:
            get_start_time = time.time()
            df = self.input_queue.get()
            get_end_time = time.time()
            get_diff = get_end_time - get_start_time
            if get_diff > 1:
                logger.warning("Waited %fs to retrieve encode task", get_diff)

            if isinstance(df, StopReading):
                logger.info("StopReading received in encode worker")
                break

            try:
                logger.debug("Starting to encode batch with %d rows and %d columns", df.shape[0], df.shape[1] - 1)
                compress_total_time = 0
                enqueue_total_time = 0
                encode_start_time = time.time()
                for batches in extract_nominal_batches_by_channel(
                    df, timestamp_column=self.timestamp_column, batch_size=self.batch_size
                ):
                    batches_json = {
                        "batches": batches,
                        "dataSourceRid": data_source_rid,
                    }

                    compress_start_time = time.time()
                    compressed_data = _gzip_compress(batches_json, level=self.compression_level)
                    compress_end_time = time.time()
                    compress_diff = compress_end_time - compress_start_time

                    enqueue_start_time = time.time()
                    self.output_queue.put(compressed_data)
                    enqueue_end_time = time.time()
                    enqueue_diff = enqueue_end_time - enqueue_start_time

                    if enqueue_diff > 1:
                        logger.warning("Waited %fs to enqueue gzipped content", enqueue_diff)

                    compress_total_time += compress_diff
                    enqueue_total_time += enqueue_diff
                    newly_encoded_points = sum([len(batch["timestamps"]) for batch in batches])
                    self.ctr.increment(newly_encoded_points)

                encode_end_time = time.time()
                encode_diff = encode_end_time - encode_start_time

                logger.info(
                    "Spent %fs encoding batch with %d points (%fs compressing, %fs enqueueing, %fs rest)",
                    encode_diff,
                    df.shape[0] * (df.shape[1] - 1),
                    compress_total_time,
                    enqueue_total_time,
                    encode_diff - compress_total_time - enqueue_total_time,
                )
            except Exception:
                logger.exception("Failed to encode dataframe")


class _UploadWorker:
    def __init__(self, auth_header: str, base_url: str, input_queue, num_retries: int, ctr: SharedCounter):
        self.auth_header = auth_header
        self.base_url = base_url
        self.input_queue = input_queue
        self.num_retries = num_retries
        self.ctr = ctr

    def upload(self) -> None:
        headers = {
            "Authorization": self.auth_header,
            "Content-type": "application/json",
            "Content-Encoding": "gzip",
        }
        write_url = f"{self.base_url}/storage/writer/v1/columnar"
        while True:
            get_start_time = time.time()
            to_send = self.input_queue.get()
            get_end_time = time.time()
            get_diff = get_end_time - get_start_time

            if isinstance(to_send, StopReading):
                logger.info("StopReading received in upload worker")
                break
            elif get_diff > 1:
                logger.warning("Waited %fs to get upload task", get_diff)

            for idx in range(self.num_retries):
                try:
                    post_start_time = time.time()
                    resp = requests.post(write_url, data=to_send, headers=headers)
                    post_end_time = time.time()
                    post_diff = post_end_time - post_start_time
                    if resp.ok:
                        logger.debug("Posted batch in %fs (try %d/%d)", post_diff, idx + 1, self.num_retries)
                        self.ctr.increment(len(to_send))
                        break
                    resp.raise_for_status()
                except Exception:
                    logger.exception(
                        "Error from response (%d/%d): %s", idx + 1, self.num_retries, resp.content.decode()
                    )
