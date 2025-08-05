from __future__ import annotations

import collections
import concurrent.futures
import functools
import logging
import os
import pathlib
import re

from iads_parser.archive_info import IadsArchiveInfo
from iads_parser.channel_info import IadsChannelInfo
from iads_parser.graph_utils import dfs_iterative, find_all_trees
from iads_parser.iadsread import iadsread

logger = logging.getLogger(__name__)


class IadsArchiveScanner:
    def __init__(self, archive_path: pathlib.Path, num_workers: int | None = None):
        self._archive_path = archive_path
        self._num_workers = os.cpu_count() or 1 if num_workers is None else num_workers

    @functools.cache
    def archive_info(self) -> IadsArchiveInfo:
        logger.info("Loading iads archive info: '%s'", self._archive_path)
        return IadsArchiveInfo.from_archive_info(self._archive_path)

    @functools.cache
    def channel_names(self) -> list[str]:
        logger.info("Loading channel names from iads archive: '%s'", self._archive_path)
        return [channel for channel in iadsread(self._archive_path, query=True) if channel]

    @functools.cache
    def channel_info(self, channel_name: str) -> IadsChannelInfo:
        if channel_name not in self.channel_names():
            raise ValueError(f"Channel '{channel_name}' not found in IADs archive '{self._archive_path}'")

        return IadsChannelInfo.from_archive_info(self._archive_path, channel_name, self.archive_info().start_time.year)

    @functools.cache
    def channels(self) -> dict[str, IadsChannelInfo]:
        start_year = self.archive_info().start_time.year

        channel_data = {}
        with concurrent.futures.ProcessPoolExecutor(max_workers=self._num_workers) as pool:
            futures = {
                pool.submit(
                    IadsChannelInfo.from_archive_info, self._archive_path, channel_name, start_year
                ): channel_name
                for channel_name in self.channel_names()
            }
            for fut in concurrent.futures.as_completed(futures):
                channel_name = futures[fut]
                ex = fut.exception()
                if ex is not None:
                    logger.exception("Failed to retrieve channel info for '%s'", channel_name)
                    continue

                channel_info = fut.result()
                if channel_info.start_time is None or channel_info.end_time is None or channel_info.update_rate == 0.0:
                    continue

                if channel_info.name in channel_data:
                    logger.warning("Duplicate channel name detected: %s", channel_info.name)
                    continue

                channel_data[channel_info.name] = channel_info

        return channel_data

    @functools.cache
    def derived_channels(self) -> dict[str, IadsChannelInfo]:
        return {
            channel_name: channel_info
            for channel_name, channel_info in self.channels().items()
            if channel_info.type == "derived"
        }

    @functools.cache
    def blob_channels(self) -> dict[str, IadsChannelInfo]:
        return {
            channel_name: channel_info
            for channel_name, channel_info in self.channels().items()
            if channel_info.type == "blob"
        }

    @functools.cache
    def _blob_relatives(self, channel: str) -> set[str]:
        # undirected_graph = _build_undirected_graph(self._channel_dependencies())
        visited = set()
        dfs_iterative(channel, visited, self._channel_dependencies())
        return visited.intersection(self.blob_channels())

    @functools.cache
    def _channel_dependencies(self) -> dict[str, set[str]]:
        dependencies = {channel_name: set() for channel_name in self.channels()}
        for channel_name, channel in self.channels().items():
            words = [word.strip() for word in re.split(r"[,\(\)\*\-\+\/\^ ]", channel.expression) if word.strip()]
            dependencies[channel_name] = set([word for word in words if word in dependencies and word != channel_name])
        return dependencies

    @functools.cache
    def _channel_upstreams(self) -> dict[str, set[str]]:
        dependencies = self._channel_dependencies()
        upstreams = {dep: set() for dep in dependencies}
        for channel_name, deps in dependencies.items():
            for dep in deps:
                upstreams[dep].add(channel_name)

        return upstreams

    @functools.cache
    def _channel_trees(self) -> list[set[str]]:
        return find_all_trees(self._channel_dependencies())

    def _partition_blob_descendents(self, channels: set[str]) -> list[set[str]]:
        blob_deps = {ch: self._blob_relatives(ch) for ch in channels}
        rev_blob_deps = collections.defaultdict(set)
        for ch, deps in blob_deps.items():
            rev_blob_deps[tuple(sorted(deps))].add(ch)
        return list(rev_blob_deps.values())

    @functools.cache
    def _channel_read_groups(self, max_update_rate_per_slice: int) -> list[tuple[float, set[str]]]:
        read_groups = []
        all_channels = self.channels()

        trees = self._channel_trees()
        for tree in trees:
            # Don't read blob channels
            blobless = [node for node in tree if all_channels[node].type != "blob"]
            if not blobless:
                continue

            tree_by_level = collections.defaultdict(set)
            for node in blobless:
                tree_by_level[all_channels[node].update_rate].add(node)

            for level, tree_level in tree_by_level.items():
                # For each level and the associated nodes, partition the nodes by the unique set of
                # blob channels they depend upon.
                #
                # For each group of blob descendents, if the total cost exceeds the max update rate per slice,
                # subdivide procedurally.
                for descendent_group in self._partition_blob_descendents(tree_level):
                    level_cost = level * len(descendent_group)
                    if level_cost <= max_update_rate_per_slice:
                        read_groups.append((level, descendent_group))
                        continue

                    ctr = 0
                    chunk = set()
                    for node in descendent_group:
                        if ctr + level >= max_update_rate_per_slice:
                            read_groups.append((level, chunk))
                            ctr = 0
                            chunk = set()

                        chunk.add(node)
                        ctr += level

                    if chunk:
                        read_groups.append((level, chunk))

        return read_groups
