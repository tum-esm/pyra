import json
import os
from typing import Any, Generator
import pytest
import tum_esm_utils
from packages.core import types

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXISTING_TEST_FILE_PATH = os.path.join(PROJECT_DIR, "pyproject.toml")

SAMPLE_CONFIG = types.Config(
    general=types.config.GeneralConfig(
        version="5.0.0",
        seconds_per_core_iteration=30,
        test_mode=True,
        station_id="...",
        min_sun_elevation=11,
    ),
    opus=types.config.OpusConfig(
        em27_ip=tum_esm_utils.validators.StrictSimpleIPv4Adress("10.10.0.1"),
        executable_path=tum_esm_utils.validators.StrictFilePath(EXISTING_TEST_FILE_PATH),
        experiment_path=tum_esm_utils.validators.StrictFilePath(EXISTING_TEST_FILE_PATH),
        macro_path=tum_esm_utils.validators.StrictFilePath(EXISTING_TEST_FILE_PATH),
        username="Default",
        password="...",
        automatic_peak_positioning=True,
        automatic_peak_positioning_dcmin=0.02,
        interferogram_path="",
    ),
    camtracker=types.config.CamtrackerConfig(
        config_path=tum_esm_utils.validators.StrictFilePath(EXISTING_TEST_FILE_PATH),
        executable_path=tum_esm_utils.validators.StrictFilePath(EXISTING_TEST_FILE_PATH),
        working_directory_path=tum_esm_utils.validators.StrictDirectoryPath(PROJECT_DIR),
        learn_az_elev_path=tum_esm_utils.validators.StrictFilePath(EXISTING_TEST_FILE_PATH),
        sun_intensity_path=tum_esm_utils.validators.StrictFilePath(EXISTING_TEST_FILE_PATH),
        motor_offset_threshold=10,
        restart_if_logs_are_too_old=True,
        restart_if_cover_remains_closed=True,
    ),
    error_email=types.config.ErrorEmailConfig(
        smtp_host="smtp.gmail.com",
        smtp_port=587,
        smtp_username="...",
        smtp_password="...",
        sender_address="pyra.technical.user@gmail.com",
        notify_recipients=True,
        recipients="your@mail.com",
    ),
    measurement_decision=types.config.MeasurementDecisionConfig(
        mode="automatic",
        manual_decision_result=False,
        cli_decision_result=False,
    ),
    measurement_triggers=types.config.MeasurementTriggersConfig(
        consider_time=True,
        consider_sun_elevation=True,
        consider_helios=False,
        start_time=types.config.TimeDict(hour=7, minute=0, second=0),
        stop_time=types.config.TimeDict(hour=21, minute=0, second=0),
        min_sun_elevation=0,
        shutdown_grace_period=300,
    ),
    tum_enclosure=None,
    helios=None,
    upload=None,
)


def save_file(original_path: str, temporary_path: str, test_content: str) -> None:
    """Back up the original file if it exists and write the test content in its place."""
    assert not os.path.exists(temporary_path)

    try:
        os.rename(original_path, temporary_path)
    except FileNotFoundError:
        pass

    with open(original_path, "w") as f:
        f.write(test_content)


def restore_file(original_path: str, temporary_path: str) -> None:
    """Remove the test file and restore the original if a backup exists."""
    os.remove(original_path)
    try:
        os.rename(temporary_path, original_path)
    except FileNotFoundError:
        pass


@pytest.fixture()
def sample_config() -> Generator[types.Config, None, None]:
    """
    Store the original config.json file under a different name.
    Restore it after the tests are done.

    Yields a sample config.
    """

    original_config_path = os.path.join(PROJECT_DIR, "config", "config.json")
    temporary_config_path = os.path.join(PROJECT_DIR, "config", "config.tmp.json")
    config_string = SAMPLE_CONFIG.model_dump_json(indent=4)
    save_file(original_config_path, temporary_config_path, config_string)

    # run the respective test
    yield SAMPLE_CONFIG

    restore_file(original_config_path, temporary_config_path)


@pytest.fixture()
def original_config() -> Any:
    """
    Store the original config.json file under a different name.
    Restore it after the tests are done.

    Yields the original config (from config.json).
    """

    original_config_path = os.path.join(PROJECT_DIR, "config", "config.json")
    temporary_config_path = os.path.join(PROJECT_DIR, "config", "config.tmp.json")

    assert os.path.isfile(original_config_path)
    with open(original_config_path) as f:
        config_string = f.read()
    save_file(original_config_path, temporary_config_path, config_string)

    # run the respective test
    yield json.loads(config_string)

    restore_file(original_config_path, temporary_config_path)


@pytest.fixture()
def empty_logs() -> Generator[None, None, None]:
    """
    Store the original info.log and debug.log file under a
    different name. Restore them after the tests are done.

    Yields nothing, but the log files are emtpy.
    """
    original_info_logs_path = os.path.join(PROJECT_DIR, "logs", "info.log")
    temporary_info_logs_path = os.path.join(PROJECT_DIR, "logs", "info.tmp.log")
    save_file(original_info_logs_path, temporary_info_logs_path, "")

    original_debug_logs_path = os.path.join(PROJECT_DIR, "logs", "debug.log")
    temporary_debug_logs_path = os.path.join(PROJECT_DIR, "logs", "debug.tmp.log")
    save_file(original_debug_logs_path, temporary_debug_logs_path, "")

    # run the respective test
    yield

    restore_file(original_info_logs_path, temporary_info_logs_path)
    restore_file(original_debug_logs_path, temporary_debug_logs_path)
