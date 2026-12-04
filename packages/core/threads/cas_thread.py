import datetime
import threading
import time
import traceback

import tum_esm_utils

from packages.core import interfaces, types, utils

from .abstract_thread import AbstractThread


class CASThread(AbstractThread):
    """Thread for to evaluate whether to conduct measurements or not.

    CAS = Condition Assessment System."""

    logger_origin = "cas-thread"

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
            target=CASThread.main,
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

        logger = utils.Logger(origin="cas", lock=logs_lock)
        logger.info("Starting Condition Assessment System (CAS) thread.")
        last_good_automatic_decision: float = 0
        last_bad_weather_detection: float = 0
        last_bad_weather_reason = ""
        last_bad_aemet_ups_state: float = 0

        state_lock = tum_esm_utils.sqlitelock.SQLiteLock(
            filepath=interfaces.state_interface.STATE_LOCK_PATH,
            timeout=interfaces.state_interface.STATE_LOCK_TIMEOUT,
            poll_interval=interfaces.state_interface.STATE_LOCK_POLL_INTERVAL,
        )
        exceptions_interface = interfaces.ExceptionsInterface(state_lock, logger)
        thread_start_time = time.time()

        while True:
            try:
                t1 = time.time()
                logger.debug("Starting iteration")

                if (t1 - thread_start_time) > 43200:
                    # Windows happens to have a problem with long-running multiprocesses/multithreads
                    logger.debug(
                        "Stopping and restarting thread after 12 hours for stability reasons"
                    )
                    return

                logger.debug("Loading configuration file")
                config = types.Config.load()
                if config.general.test_mode:
                    time.sleep(0.1)  # for the tests to work

                logger.debug("Loading state file")
                state = interfaces.StateInterface.load_state(state_lock, logger)

                # FETCH COORDINATES AND SUN ELEVATION

                camtracker_coordinates = utils.Astronomy.get_camtracker_coordinates(config)
                logger.debug(
                    f"Coordinates used from CamTracker (lat, lon, alt): {camtracker_coordinates}."
                )
                sun_elevation = utils.Astronomy.get_current_sun_elevation(
                    config,
                    lat=camtracker_coordinates[0],
                    lon=camtracker_coordinates[1],
                    alt=camtracker_coordinates[2],
                )
                min_sun_elevation = config.general.min_sun_elevation
                logger.info(
                    f"The sun is at {sun_elevation}°. The general minimum is {min_sun_elevation}°."
                )

                # BAD WEATHER DETECTION

                weather_reason: str = ""
                if state.aemet_enclosure_state.closed_due_to_rain:
                    weather_reason = "the AEMET cover was closed due to rain"
                elif state.tum_enclosure_state.state.rain:
                    weather_reason = "the TUM enclosure reported rain"
                elif state.aemet_enclosure_state.closed_due_to_wind_velocity:
                    weather_reason = "the AEMET cover was closed due to wind speed"
                elif state.aemet_enclosure_state.closed_due_to_internal_air_temperature:
                    weather_reason = "the AEMET cover was closed due to internal air temperature"
                elif state.aemet_enclosure_state.closed_due_to_external_air_temperature:
                    weather_reason = "the AEMET cover was closed due to external temperature"
                elif state.aemet_enclosure_state.closed_due_to_internal_relative_humidity:
                    weather_reason = "the AEMET cover was closed due to internal humidity"
                elif state.aemet_enclosure_state.closed_due_to_external_relative_humidity:
                    weather_reason = "the AEMET cover was closed due to external humidity"

                if weather_reason != "":
                    last_bad_weather_detection = time.time()
                    last_bad_weather_reason = weather_reason
                elif config.tum_enclosure is not None or config.aemet_enclosure is not None:
                    if (
                        state.tum_enclosure_state.state.rain is None
                        and state.aemet_enclosure_state.closed_due_to_rain is None
                    ):
                        logger.info("Rain status is unavailable.")
                    else:
                        logger.info("No rain is currently reported.")

                helios_status = {
                    "yes": "good",
                    "no": "bad",
                    "inconclusive": "inconclusive (waiting for enough images)",
                    None: "uninitialized",
                }[state.helios_indicates_good_conditions]
                logger.info(f"Helios sun conditions: {helios_status}.")

                # DECIDING WHETHER TO MEASURE

                d = config.measurement_decision
                logger.info(f"Decision mode for measurements is: {d.mode}.")

                should_measure: bool
                seconds_since_bad_weather = time.time() - last_bad_weather_detection
                if seconds_since_bad_weather < 180:
                    if weather_reason != "":
                        logger.info(f"Measurements are blocked because {weather_reason}.")
                    else:
                        logger.info(
                            f"The weather hold has {180 - seconds_since_bad_weather:.1f} seconds left. "
                            f"The last report indicated that {last_bad_weather_reason}."
                        )
                    should_measure = False
                else:
                    if d.mode == "manual":
                        should_measure = d.manual_decision_result
                        logger.info(
                            f"Manual mode {'requests' if should_measure else 'disables'} measurements."
                        )
                        if min_sun_elevation > sun_elevation:
                            logger.info(
                                "Sun elevation is below the general minimum for manual measurements."
                            )
                            should_measure = False
                    elif d.mode == "cli":
                        should_measure = d.cli_decision_result
                        logger.info(
                            f"The CLI {'requested' if should_measure else 'disabled'} measurements."
                        )
                    else:
                        should_measure = CASThread.get_automatic_decision(
                            config, logger, state, sun_elevation
                        )
                        if should_measure:
                            last_good_automatic_decision = time.time()
                        else:
                            time_since_last_good_decision = (
                                time.time() - last_good_automatic_decision
                            )
                            if (
                                time_since_last_good_decision
                                < config.measurement_triggers.shutdown_grace_period
                            ):
                                should_measure = True
                                logger.info(
                                    f"Last good automatic decision was {time_since_last_good_decision:.2f} seconds ago. Waiting for {config.measurement_triggers.shutdown_grace_period} seconds of bad conditions until shutting down."
                                )

                # Apply the UPS check after all decision modes and grace periods.
                if (
                    (config.aemet_enclosure is not None)
                    and (config.aemet_enclosure.connect_to_ups)
                    and (config.aemet_enclosure.use_ups_shutdown_logic)
                    and (state.aemet_enclosure_state.ups_state_allows_measurements is not None)
                ):
                    if state.aemet_enclosure_state.ups_state_allows_measurements:
                        seconds_since_bad_ups_state = time.monotonic() - last_bad_aemet_ups_state
                        if (last_bad_aemet_ups_state != 0) and (seconds_since_bad_ups_state < 300):
                            should_measure = False
                            logger.info(
                                f"The AEMET UPS indicates power is available again. Starting measurements once this condition remains for 5 minutes. {300 - seconds_since_bad_ups_state:.1f} seconds left."
                            )
                    else:
                        last_bad_aemet_ups_state = time.monotonic()
                        should_measure = False
                        logger.info(
                            "The AEMET UPS indicates no power. Measurements will be stopped."
                        )

                # UPDATE STATE

                with interfaces.StateInterface.update_state(state_lock, logger) as s:
                    s.position.latitude = camtracker_coordinates[0]
                    s.position.longitude = camtracker_coordinates[1]
                    s.position.altitude = camtracker_coordinates[2]
                    s.position.sun_elevation = sun_elevation
                    s.measurements_should_be_running = should_measure
                    if (s.last_bad_weather_detection is None) or (
                        s.last_bad_weather_detection < last_bad_weather_detection
                    ):
                        s.last_bad_weather_detection = last_bad_weather_detection
                exceptions_interface.resolve_exception("cas")

                logger.info(
                    "CAS requests measurements."
                    if should_measure
                    else "CAS requests no measurements."
                )

                # SLEEP

                t2 = time.time()
                sleep_time = max(5, config.general.seconds_per_core_iteration - (t2 - t1))
                logger.debug(f"Sleeping {sleep_time:.2f} seconds")
                time.sleep(sleep_time)

            except Exception as e:
                logger.exception(e)
                exceptions_interface.add_exception(
                    "cas",
                    e,
                    traceback=traceback.format_exc(),
                )

    @staticmethod
    def get_automatic_decision(
        config: types.Config,
        logger: utils.Logger,
        state: types.StateObject,
        current_sun_elevation: float,
    ) -> bool:
        """Evaluates the activated automatic mode triggers (Sun Angle,
        Time, Helios). Reads the config to consider activated measurement
        triggers. Evaluates active measurement triggers and combines their
        states by logical conjunction."""

        triggers = config.measurement_triggers
        consider_helios = triggers.consider_helios and config.helios is not None
        if triggers.consider_helios and not consider_helios:
            logger.warning("Helios is not configured, but is set as a trigger.")
        if not (triggers.consider_sun_elevation or triggers.consider_time or consider_helios):
            logger.warning("No triggers are activated. This might be a mistake.")
            return False

        should_measure = True
        if triggers.consider_sun_elevation:
            if config.general.min_sun_elevation > triggers.min_sun_elevation:
                logger.warning(
                    "`config.general.min_sun_elevation` is higher than `config.measurement_triggers.min_sun_elevation`. This might be a mistake."
                )
            min_sun_elevation = max(config.general.min_sun_elevation, triggers.min_sun_elevation)
            sun_ok = current_sun_elevation > min_sun_elevation
            logger.info(
                f"The sun is {'above' if sun_ok else 'at or below'} the automatic minimum of {min_sun_elevation}°."
            )
            should_measure = should_measure and sun_ok

        if triggers.consider_time:
            start = triggers.start_time.as_datetime_time()
            stop = triggers.stop_time.as_datetime_time()
            now = datetime.datetime.now().time()
            time_ok = start < now < stop
            logger.info(
                f"The local time is {now:%H:%M:%S}, {'inside' if time_ok else 'outside'} "
                f"the automatic measurement window from {start} to {stop}."
            )
            should_measure = should_measure and time_ok

        if consider_helios:
            helios_ok = state.helios_indicates_good_conditions == "yes"
            logger.info(
                "The Helios trigger passed." if helios_ok else "The Helios trigger did not pass."
            )
            should_measure = should_measure and helios_ok
        return should_measure
