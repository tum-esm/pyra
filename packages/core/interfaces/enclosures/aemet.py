from typing import Any, Literal, Optional, cast
import datetime
import time
import requests
import requests.auth
import urllib.parse
import asyncio
import pysnmp.hlapi.v3arch.asyncio as snmp  # type: ignore[import-untyped]

import tum_esm_utils
from packages.core import utils, types, interfaces


class AEMETUPSInterface:
    """Interface class providing synchronous access to the AEMET UPS metrics over SNMPv3."""

    _OIDS = {
        "output_source": "1.3.6.1.2.1.33.1.4.1.0",  # 3=Red, 4=Battery, 5=Bypass
        "input_voltage": "1.3.6.1.2.1.33.1.3.3.1.3.1",
        "output_voltage": "1.3.6.1.2.1.33.1.4.4.1.2.1",
        "battery_charge_percent": "1.3.6.1.2.1.33.1.2.4.0",
        "output_load_percent": "1.3.6.1.2.1.33.1.4.4.1.5.1",
        "est_time_remaining_minutes": "1.3.6.1.2.1.33.1.2.3.0",
        "battery_status": "1.3.6.1.2.1.33.1.2.1.0",
    }

    def __init__(
        self,
        ip: str,
        port: int,
        username: str,
        password: str,
        logger: utils.Logger,
    ) -> None:
        self.ip: str = ip
        self.port: int = port
        self.username: str = username
        self.password: str = password
        self.logger = logger

        if len(self.username) < 1:
            raise ValueError(
                "Set UPS SNMP username to the SNMPv3 authentication username has to have at least 1 character."
            )
        if len(self.password) < 8:
            raise ValueError(
                "Set UPS SNMP password to the SNMPv3 authentication passphrase has to have at least 8 characters."
            )

    def get_current_state(self) -> dict[str, int | None]:
        """Read both voltages in volts and both percentages. Missing values are None."""
        readings: dict[str, int] = asyncio.run(
            self._read_oids(list(AEMETUPSInterface._OIDS.values())),
        )
        return {key: readings.get(oid) for key, oid in AEMETUPSInterface._OIDS.items()}

    async def _read_oids(
        self,
        oids: list[str],
    ) -> dict[str, int]:
        user = snmp.UsmUserData(
            self.username, authKey=self.password, authProtocol=snmp.USM_AUTH_HMAC96_MD5
        )
        with snmp.SnmpEngine() as engine:
            target = await snmp.UdpTransportTarget.create(  # type: ignore[union-attr]
                (self.ip, self.port), timeout=2, retries=2
            )
            error_indication, error_status, _, variable_bindings = await snmp.get_cmd(  # type: ignore[union-attr]
                engine,
                user,
                target,
                snmp.ContextData(),
                *(snmp.ObjectType(snmp.ObjectIdentity(oid)) for oid in oids),
                lookupMib=False,
            )
        if error_indication or error_status:
            self.logger.warning(f"SNMP request failed: {error_indication or error_status}")
            return {}

        readings: dict[str, int] = {}
        for oid, value in variable_bindings:  # type: ignore[union-attr]
            if isinstance(value, snmp.Integer32):
                readings[str(oid)] = int(value)  # type: ignore[union-attr]
        return readings


class AEMETTasmotaPlugInterface:
    """Interface class providing access to the AEMET Tasmota plug metrics over HTTP."""

    def __init__(
        self,
        ip_address: str,
        port: int,
        username: str,
        password: str,
    ) -> None:
        self.ip_address = ip_address
        self.port = port
        self.username = username
        self.password = password

    def _request(self, command: str) -> dict[str, Any]:
        auth: Optional[requests.auth.HTTPBasicAuth] = None

        try:
            response = requests.get(
                f"http://{self.ip_address}:{self.port}/cm",
                params={"cmnd": command},
                auth=auth,
                timeout=5,
            )
            response.raise_for_status()
            return cast(dict[str, Any], response.json())
        except Exception as e:
            raise types.AEMETDataloggerError(
                f"Failed to send command '{command}' to Tasmota plug: {e}"
            ) from e

    def power_on(self) -> None:
        self._request("Power ON")
        time.sleep(1)
        new_state = self.get_power_state()
        if not new_state:
            raise types.AEMETDataloggerError(
                "Failed to turn on the Tasmota plug - power state did not update."
            )

    def power_off(self) -> None:
        self._request("Power OFF")
        time.sleep(1)
        new_state = self.get_power_state()
        if new_state:
            raise types.AEMETDataloggerError(
                "Failed to turn off the Tasmota plug - power state did not update."
            )

    def get_power_state(self) -> bool:
        answer = self._request("Power")
        try:
            return answer.get("POWER") == "ON"
        except Exception as e:
            raise types.AEMETDataloggerError(
                f"Unexpected response from Tasmota plug when getting power state: {answer}"
            ) from e

    def get_throughput_state(self) -> dict[str, float]:
        answer = self._request("Status 8")
        try:
            energy_data = answer["StatusSNS"]["ENERGY"]
            return {
                "em27_voltage": float(energy_data["Voltage"]),
                "em27_current": float(energy_data["Current"]),
                "em27_power": float(energy_data["Power"]),
            }
        except Exception as e:
            raise types.AEMETDataloggerError(
                f"Unexpected response from Tasmota plug when getting energy state: {answer}"
            ) from e


class AEMETEnclosureInterface:
    def __init__(
        self,
        config: types.aemet.AEMETEnclosureConfig,
        state_lock: tum_esm_utils.sqlitelock.SQLiteLock,
        logger: utils.Logger,
    ) -> None:
        self.enclosure_config = config
        self.state_lock = state_lock
        self.logger = logger
        self.state = interfaces.StateInterface.load_state(state_lock, logger).aemet_enclosure_state

        self.tasmota_plug: AEMETTasmotaPlugInterface | None = None
        self.ups: AEMETUPSInterface | None = None
        self._set_up_additional_interfaces(config)

    def _run_command(self, command: str, **kwargs: str | int) -> Any:
        try:
            response = requests.get(
                (
                    f"http://{self.enclosure_config.datalogger_ip.root}:{self.enclosure_config.datalogger_port}/csapi/"
                    + f"?command={command}&format=json&"
                    + urllib.parse.urlencode(kwargs, safe=":")
                ),
                auth=requests.auth.HTTPBasicAuth(
                    self.enclosure_config.datalogger_username,
                    self.enclosure_config.datalogger_password,
                ),
                timeout=5,
            )
        except requests.exceptions.RequestException as e:
            raise types.AEMETDataloggerError(f"Datalogger request '{command}' failed") from e
        return response.json()

    def _set_value(self, uri: str, value: str | int) -> None:
        self._run_command("SetValueEx", uri=uri, value=value)

    def _set_up_additional_interfaces(self, config: types.aemet.AEMETEnclosureConfig) -> None:
        self.tasmota_plug = None
        if config.use_em27_power_plug:
            self.tasmota_plug = AEMETTasmotaPlugInterface(
                ip_address=config.em27_power_plug_ip.root,
                port=config.em27_power_plug_port,
                username=config.em27_power_plug_username,
                password=config.em27_power_plug_password,
            )

        self.ups = None
        if config.connect_to_ups:
            try:
                self.ups = AEMETUPSInterface(
                    ip=config.ups_ip.root,
                    port=config.ups_port,
                    username=config.ups_username,
                    password=config.ups_password,
                    logger=self.logger,
                )
            except ValueError as e:
                self.logger.warning(f"Could not configure AEMET UPS: {e}")
                self.ups = None

    def update_config(
        self,
        new_config: types.aemet.AEMETEnclosureConfig,
    ) -> None:
        """Update the internally used config (executed at the)
        beginning of enclosure-control's run-function.

        Reconnecting to Datalogger, when IP has changed."""

        self.enclosure_config = new_config
        if new_config.use_ups_shutdown_logic is False:
            self.state.ups_state_allows_measurements = True
            self.state.ups_battery_charge_percent = None
            self.state.ups_estimated_time_remaining_minutes = None
        self._set_up_additional_interfaces(new_config)

    @staticmethod
    def _get_new_ups_decision(
        enclosure_config: types.aemet.AEMETEnclosureConfig,
        current_state: types.aemet.AEMETEnclosureState,
        new_state: types.aemet.AEMETEnclosureState,
    ) -> bool:
        if enclosure_config.use_ups_shutdown_logic is False:
            return True

        # currentval, newval, lowerthres, upperthres
        metrics: list[tuple[float | None, float | None, float, float]] = []

        if enclosure_config.ups_threshold_metric in ("charge", "both"):
            metrics.append(
                (
                    current_state.ups_battery_charge_percent,
                    new_state.ups_battery_charge_percent,
                    enclosure_config.ups_shutdown_charge_threshold,
                    enclosure_config.ups_resume_charge_threshold,
                )
            )
        if enclosure_config.ups_threshold_metric in ("remaining-time", "both"):
            metrics.append(
                (
                    current_state.ups_estimated_time_remaining_minutes,
                    new_state.ups_estimated_time_remaining_minutes,
                    enclosure_config.ups_shutdown_time_threshold,
                    enclosure_config.ups_resume_time_threshold,
                )
            )

        previous_state_signals: list[bool | None | Literal["intermediate"]] = []
        current_state_signals: list[bool | None | Literal["intermediate"]] = []
        for previous, current, lower, upper in metrics:
            if previous is None:
                previous_state_signals.append(None)
            else:
                if previous < lower:
                    previous_state_signals.append(False)
                elif previous >= upper:
                    previous_state_signals.append(True)
                else:
                    previous_state_signals.append("intermediate")
            if current is None:
                current_state_signals.append(None)
            else:
                if current < lower:
                    current_state_signals.append(False)
                elif current >= upper:
                    current_state_signals.append(True)
                else:
                    current_state_signals.append("intermediate")

        # only change something if all signals are not None for two consecutive readings
        if not any((signal is None) for signal in (previous_state_signals + current_state_signals)):
            # if all signals are True for two consecutive readings, allow measurements
            if all((signal is True) for signal in (previous_state_signals + current_state_signals)):
                return True

            # if any signal is False for two consecutive readings, disallow measurements
            for signal_index in range(len(previous_state_signals)):
                if (previous_state_signals[signal_index] is False) and (
                    current_state_signals[signal_index] is False
                ):
                    return False

        # in all other cases, don't change anything
        return {
            True: True,
            False: False,
            None: True,
        }[current_state.ups_state_allows_measurements]

    def read(
        self,
        immediate_write_to_central_state: bool = True,
    ) -> types.aemet.AEMETEnclosureState:
        try:
            out = self._run_command("DataQuery", mode="most-recent", uri="dl:Public")
            headers = [field["name"] for field in out["head"]["fields"]]

            new_state: Optional[types.aemet.AEMETEnclosureState] = None
            if len(out["data"]) > 0:
                d = dict(zip(headers, out["data"][0]["vals"]))
                new_state = types.aemet.AEMETEnclosureState.model_validate(d)
                if self.tasmota_plug is not None:
                    new_state.em27_has_power = self.tasmota_plug.get_power_state()
                    throughput_state = self.tasmota_plug.get_throughput_state()
                    new_state.em27_voltage = throughput_state["em27_voltage"]
                    new_state.em27_current = throughput_state["em27_current"]
                    new_state.em27_power = throughput_state["em27_power"]

                new_state.dt = datetime.datetime.now(tz=datetime.timezone.utc)
                if new_state.auto_mode is None:
                    new_state = None

            if new_state is None:
                self.logger.warning("Datalogger returned null data")
                if self.state.dt is None:
                    raise types.AEMETDataloggerError(
                        "Datalogger returned invalid state, and no previous valid state available."
                    )
                elif self.state.dt < (
                    datetime.datetime.now(tz=datetime.timezone.utc) - datetime.timedelta(minutes=3)
                ):
                    raise types.AEMETDataloggerError(
                        "Datalogger returned invalid state, and the latest valid state is older than 3 minutes."
                    )
                else:
                    return self.state
            else:
                if self.ups is not None:
                    try:
                        ups_state = self.ups.get_current_state()
                    except Exception as e:
                        self.logger.warning(f"Could not read AEMET UPS state ({type(e).__name__})")
                    else:
                        new_state.ups_output_source = ups_state.get("output_source")
                        new_state.ups_input_voltage = ups_state.get("input_voltage")
                        new_state.ups_output_voltage = ups_state.get("output_voltage")
                        new_state.ups_battery_charge_percent = ups_state.get(
                            "battery_charge_percent"
                        )
                        new_state.ups_output_load_percent = ups_state.get("output_load_percent")
                        new_state.ups_estimated_time_remaining_minutes = ups_state.get(
                            "est_time_remaining_minutes"
                        )
                        new_state.ups_battery_status = ups_state.get("battery_status")

                new_state.ups_state_allows_measurements = self._get_new_ups_decision(
                    self.enclosure_config, self.state, new_state
                )

                self.state = new_state
                if immediate_write_to_central_state:
                    with interfaces.StateInterface.update_state(self.state_lock, self.logger) as s:
                        s.aemet_enclosure_state = new_state
                return new_state
        except types.AEMETDataloggerError:
            raise
        except Exception as e:
            raise types.AEMETDataloggerError() from e

    def set_sun_evaluation_by_pyra(self, sun_evaluation_by_pyra: Literal[0, 1]) -> None:
        self.logger.info(f"Setting sun evaluation by PYRA to {sun_evaluation_by_pyra}")
        self._set_value("dl:Public.SUN_EVALUATION_BY_PYRA", sun_evaluation_by_pyra)
        dt = tum_esm_utils.timing.wait_for_condition(
            is_successful=lambda: self.read().sun_evaluation_by_pyra == sun_evaluation_by_pyra,
            timeout_seconds=30,
            timeout_message="Sun evaluation by PYRA did not update within 30 seconds.",
            check_interval_seconds=5,
        )
        self.logger.info(f"Successfully set sun evaluation by PYRA within {dt:.2f} seconds")

    def set_sun_evaluation_result(self, sun_evaluation_result: Literal[0, 1]) -> None:
        self.logger.info(f"Setting sun evaluation result to {sun_evaluation_result}")
        self._set_value("dl:Public.SUN_EVALUATION_RESULT", sun_evaluation_result)
        dt = tum_esm_utils.timing.wait_for_condition(
            is_successful=lambda: self.read().sun_evaluation_result == sun_evaluation_result,
            timeout_seconds=40,
            timeout_message="Sun evaluation result did not update within 40 seconds.",
            check_interval_seconds=5,
        )
        self.logger.info(f"Successfully set sun evaluation result within {dt:.2f} seconds")

    def set_enclosure_mode(self, mode: Literal["auto", "manual"]) -> None:
        self.logger.info(f"Setting enclosure mode to {mode}")
        if mode == "auto":
            self._set_value("dl:Public.AUTO_", 1)
        else:
            self._set_value("dl:Public.AUTO_", 0)
        dt = tum_esm_utils.timing.wait_for_condition(
            is_successful=lambda: self.read().auto_mode == (1 if mode == "auto" else 0),
            timeout_seconds=40,
            timeout_message="Enclosure mode did not update within 30 seconds.",
            check_interval_seconds=5,
        )
        self.logger.info(f"Successfully set enclosure mode within {dt:.2f} seconds")

    def set_averia_fault_code(self, new_value: int) -> None:
        """Set the averia fault code to the given value, and wait until the datalogger state reflects this change."""
        self.logger.info(f"Setting averia fault code to {new_value}")
        self._set_value("dl:Public.AVERIA", new_value)
        dt = tum_esm_utils.timing.wait_for_condition(
            is_successful=lambda: self.read().averia_fault_code == new_value,
            timeout_seconds=40,
            timeout_message="Averia fault code did not update within 30 seconds.",
            check_interval_seconds=5,
        )
        self.logger.info("Averia fault code updated successfully")
        self.logger.info(f"Successfully set averia fault code within {dt:.2f} seconds")

    def set_alert_level(self, new_value: int) -> None:
        """Set the alert level to the given value, and wait until the datalogger state reflects this change."""
        self.logger.info(f"Setting alert level to {new_value}")
        self._set_value("dl:Public.ALERTA", new_value)
        dt = tum_esm_utils.timing.wait_for_condition(
            is_successful=lambda: self.read().alert_level == new_value,
            timeout_seconds=40,
            timeout_message="Alert level did not update within 30 seconds.",
            check_interval_seconds=5,
        )
        self.logger.info(f"Successfully set alert level within {dt:.2f} seconds")

    def open_cover(self) -> None:
        state = self.read()
        if state.alert_level == 2:
            self.logger.warning("Alert level is 2, PYRA will not attempt to move the cover.")
            return

        if state.averia_fault_code is None:
            self.logger.warning(
                "Averia fault code is null, PYRA will not attempt to move the cover."
            )
            return

        if state.averia_fault_code != 0:
            self.logger.warning(
                f"Averia fault code is {state.averia_fault_code}, not moving cover until it is cleared."
            )
            return

        self.logger.info("Opening cover")
        if state.auto_mode == 1:
            self.set_enclosure_mode("manual")
        self._set_value("dl:Public.MOTOR_ON", 1)
        self._set_value("dl:Public.Estado_actual", "AF")  # open releasing fechillo
        dt = tum_esm_utils.timing.wait_for_condition(
            is_successful=lambda: self.read().pretty_cover_status == "open",
            timeout_seconds=90,
            timeout_message="Cover did not open within 90 seconds.",
            check_interval_seconds=5,
        )
        self.logger.info(f"Successfully opened cover within {dt:.2f} seconds")

    def close_cover(self) -> None:
        state = self.read()
        if state.alert_level == 2:
            self.logger.warning("Alert level is 2, PYRA will not attempt to move the cover.")
            return

        if state.averia_fault_code is None:
            self.logger.warning(
                "Averia fault code is null, PYRA will not attempt to move the cover."
            )
            return

        if state.averia_fault_code != 0:
            self.logger.warning(
                f"Averia fault code is {state.averia_fault_code}, not moving cover until it is cleared."
            )
            return

        self.logger.info("Closing cover")
        if state.auto_mode == 1:
            self.set_enclosure_mode("manual")
        self._set_value("dl:Public.MOTOR_ON", 1)
        self._set_value("dl:Public.Estado_actual", "C.")  # closing
        dt = tum_esm_utils.timing.wait_for_condition(
            is_successful=lambda: self.read().pretty_cover_status == "closed",
            timeout_seconds=90,
            timeout_message="Cover did not close within 90 seconds.",
            check_interval_seconds=5,
        )
        self.logger.info(f"Successfully closed cover within {dt:.2f} seconds")

    def set_em27_power(self, power_on: bool) -> None:
        if self.tasmota_plug is not None:
            self.logger.info(f"Turning EM27 power {'on' if power_on else 'off'}")
            if power_on:
                self.tasmota_plug.power_on()
            else:
                self.tasmota_plug.power_off()
            with interfaces.StateInterface.update_state(self.state_lock, self.logger) as s:
                s.aemet_enclosure_state.em27_has_power = power_on
                self.state.em27_has_power = power_on
