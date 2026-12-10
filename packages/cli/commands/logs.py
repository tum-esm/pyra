"""Interact with log files"""

from typing import Optional
import glob
import os
import re
import click

from packages.core import utils

logger = utils.Logger(origin="cli", lock=None)


@click.group()
def logs_command_group() -> None:
    pass


@logs_command_group.command(
    name="split-log-files-by-origin",
    help="Split a set of logfiles by origin into different files. You can use UNIX-style wildcards.",
)
@click.argument(
    "path",
    type=str,
    default="./*.log",
)
def split_log_files_by_origin(path: str) -> None:
    """Split log files by origin."""

    logger.debug(f'running command "logs split-log-files-by-origin {path}"')
    line_with_origin_pattern = re.compile(
        r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+ [^\s]+ \- ([\w\d\-_]+) \- "
    )
    # 2024-10-09 01:40:16.089891 UTC+0 - enclosure-control -

    filepaths = glob.glob(path)

    for f in filepaths:
        if not os.path.isfile(f):
            print(f"Not a file: {f}")
            continue
        if not f.endswith(".log"):
            print(f"Not a log file: {f} (has to end with `.log`)")
            continue

        print(f"Splitting {f}")
        with open(f, "r", encoding="utf-8", errors="surrogateescape") as file:
            lines = file.read().strip(" \t\n").split("\n")

        data: dict[str, list[str]] = {}
        origin: Optional[str] = None
        for line in lines:
            if line_with_origin_pattern.match(line):
                m = line_with_origin_pattern.match(line)
                assert m is not None
                origin = m.group(1)
                if origin not in data:
                    data[str(origin)] = []

            if origin is not None:
                data[origin].append(line)

        if len(data) == 0:
            print(f"No origin found in {f}")
            continue
        if len(data) == 1:
            print(f"Only one origin found in {f} (not splitting)")
            continue

        for origin, lines in data.items():
            new_path = f"{f[:-4]}-{origin}.log"
            print(f"Writing logs subset to {new_path}")
            with open(new_path, "w", encoding="utf-8", errors="surrogateescape") as file:
                file.write("\n".join(lines))
