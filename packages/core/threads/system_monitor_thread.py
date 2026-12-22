import threading
import time
import datetime
import traceback

import tum_esm_utils

from packages.core import interfaces, types, utils

from .abstract_thread import AbstractThread


class SystemMonitorThread(AbstractThread):
    """Thread for checking the system's state (CPU usage, disk utilization, etc.)"""

    logger_origin = "system-monitor-thread"

    @staticmethod
    def should_be_running(
        config: types.Config,
        logger: utils.Logger,
    ) -> bool:
        """Based on the config, should the thread be running or not?"""

        return True

    @staticmethod
    def get_new_thread_object(
        logs_lock: threading.Lock,
    ) -> threading.Thread:
        """Return a new thread object that is to be started."""
        return threading.Thread(
            target=SystemMonitorThread.main,
            daemon=True,
            args=(logs_lock,),
        )

    @staticmethod
    def main(
        logs_lock: threading.Lock,
        headless: bool = False,
    ) -> None:
        """Main entrypoint of the thread. In headless mode,
        don't write to log files but print to console."""

        logger = utils.Logger(origin="system-monitor", lock=logs_lock, just_print=headless)
        logger.info("Starting System Monitor thread")
        activity_history_interface = interfaces.ActivityHistoryInterface(logger)
        thread_start_time = time.time()
        state_lock = tum_esm_utils.sqlitelock.SQLiteLock(
            filepath=interfaces.state_interface.STATE_LOCK_PATH,
            timeout=interfaces.state_interface.STATE_LOCK_TIMEOUT,
            poll_interval=interfaces.state_interface.STATE_LOCK_POLL_INTERVAL,
        )
        exceptions_interface = interfaces.ExceptionsInterface(state_lock, logger)

        while True:
            try:
                logger.debug("Starting iteration")
                t1 = time.time()

                if (t1 - thread_start_time) > 43200:
                    # Windows happens to have a problem with long-running multiprocesses/multithreads
                    logger.debug(
                        "Stopping and restarting thread after 12 hours for stability reasons"
                    )
                    return

                # CHECK IF SYSTEM TIMEZONE IS UTC

                local_tz = datetime.datetime.now().astimezone()
                local_tz_offset = local_tz.utcoffset()
                if (local_tz_offset is not None) and (local_tz_offset != datetime.timedelta(0)):
                    local_tz_name = local_tz.tzname() or "unknown"
                    local_tz_offset_seconds = int(local_tz_offset.total_seconds())
                    local_tz_offset_hours = local_tz_offset_seconds / 3600
                    logger.warning(
                        "System timezone does not run in UTC time"
                        f"(current timezone: {local_tz_name}, UTC offset: {local_tz_offset_hours:+g}h). It works but is not recommended."
                    )

                # CPU/MEMORY USAGE AND BOOT TIME

                cpu_usage = tum_esm_utils.system.get_cpu_usage()
                logger.debug(
                    f"Current CPU usage for all cores is: {' | '.join([f'{int(u)} %' for u in cpu_usage])}."
                )

                memory_usage = tum_esm_utils.system.get_memory_usage()
                logger.debug(f"Current v_memory usage for the system is {memory_usage} %.")

                last_boot_time = tum_esm_utils.system.get_last_boot_time()
                logger.debug(f"The system is running since {last_boot_time}.")

                # DISK SPACE

                active_exception_types: list[types.KnownException] = []
                disk_space = tum_esm_utils.system.get_disk_space()
                logger.debug(f"The disk is currently filled with {disk_space} %.")
                if disk_space > 90:
                    active_exception_types.append(types.KNOWN_EXCEPTIONS.STORAGE_ERROR)
                    exceptions_interface.add_exception(
                        "system-monitor", types.KNOWN_EXCEPTIONS.STORAGE_ERROR
                    )
                    logger.error(types.KNOWN_EXCEPTIONS.STORAGE_ERROR.error_message)

                # BATTERY LEVEL

                battery_level = tum_esm_utils.system.get_system_battery()
                if battery_level is not None:
                    logger.debug(f"The battery level is {battery_level} %.")
                    if battery_level < 30:
                        active_exception_types.append(types.KNOWN_EXCEPTIONS.LOW_ENERGY_ERROR)
                        exceptions_interface.add_exception(
                            "system-monitor", types.KNOWN_EXCEPTIONS.LOW_ENERGY_ERROR
                        )
                        logger.error(types.KNOWN_EXCEPTIONS.LOW_ENERGY_ERROR.error_message)

                for exception_type in (
                    types.KNOWN_EXCEPTIONS.STORAGE_ERROR,
                    types.KNOWN_EXCEPTIONS.LOW_ENERGY_ERROR,
                ):
                    if exception_type not in active_exception_types:
                        exceptions_interface.resolve_exception("system-monitor", exception_type)
                exceptions_interface.resolve_exception(
                    "cli", types.KNOWN_EXCEPTIONS.PYRA_CORE_CRASHED
                )

                # UPDATE STATE AND FETCH RECENT ACTIVITY

                config = types.Config.load(ignore_path_existence=True)
                patience_by_identifier = config.error_email.exception_patience.model_dump(
                    by_alias=True
                )
                patience_by_identifier[types.KNOWN_EXCEPTIONS.UNEXPECTED_ERROR.identifier] = 0
                with interfaces.StateInterface.update_state(state_lock, logger) as s:
                    s.operating_system_state = types.OperatingSystemState(
                        cpu_usage=cpu_usage,
                        memory_usage=memory_usage,
                        last_boot_time=str(last_boot_time),
                        filled_disk_space_fraction=disk_space,
                    )
                    is_measuring = s.opus_state.macro_id is not None
                    has_errors = False
                    now = time.time()
                    for item in s.exceptions_state.exceptions:
                        patience = patience_by_identifier.get(item.exception_type, 300)
                        if (
                            (item.cleared_at is None)
                            and (patience != -1)
                            and ((now - item.raised_at) > patience)
                        ):
                            has_errors = True
                            break
                    new_camtracker_startups = s.activity.camtracker_startups
                    new_opus_startups = s.activity.opus_startups
                    new_cli_calls = s.activity.cli_calls
                    is_uploading = s.activity.upload_is_running

                    s.activity.camtracker_startups = 0
                    s.activity.opus_startups = 0
                    s.activity.cli_calls = 0

                # WRITE OUT UPDATED ACTIVITY HISTORY

                current_ah, current_ah_index = activity_history_interface.get()

                current_ah.is_running[current_ah_index] = 1
                current_ah.is_measuring[current_ah_index] = 1 if is_measuring else 0
                current_ah.has_errors[current_ah_index] = 1 if has_errors else 0
                current_ah.camtracker_startups[current_ah_index] += new_camtracker_startups
                current_ah.opus_startups[current_ah_index] += new_opus_startups
                current_ah.cli_calls[current_ah_index] += new_cli_calls
                current_ah.is_uploading[current_ah_index] = 1 if is_uploading else 0

                activity_history_interface.update(current_ah)
                exceptions_interface.resolve_exception(
                    "system-monitor",
                    exclude_exception_types=active_exception_types,
                )

                # SLEEP FOR 30 SECONDS

                logger.debug("Sleeping 30 seconds")
                time.sleep(30)

            except Exception as e:
                logger.exception(e)
                activity_history_interface.flush()
                exceptions_interface.add_exception(
                    "system-monitor",
                    e,
                    traceback=traceback.format_exc(),
                )
