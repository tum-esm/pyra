"""Provide synchronous access to UPS metrics over SNMPv2c."""

import asyncio
from typing import cast
import pydantic
import pysnmp.hlapi.v1arch.asyncio  # pyright: ignore[reportMissingTypeStubs]
import pysnmp.hlapi.v1arch.asyncio.slim  # pyright: ignore[reportMissingTypeStubs]

UPS_IP_ADDRESS: str = "10.2.20.79"
SNMP_PORT: int = 161

# The voltage and load table OIDs end in 1 to select the first line.
_INPUT_VOLTAGE_OID: str = "1.3.6.1.2.1.33.1.3.3.1.3.1"
_OUTPUT_VOLTAGE_OID: str = "1.3.6.1.2.1.33.1.4.4.1.2.1"
_LOAD_PERCENT_OID: str = "1.3.6.1.2.1.33.1.4.4.1.5.1"
_BATTERY_PERCENT_OID: str = "1.3.6.1.2.1.33.1.2.4.0"


class UPSState(pydantic.BaseModel):
    input_voltage: int | None
    output_voltage: int | None
    load_percent: int | None
    battery_percent: int | None


class UPSInterface:
    def __init__(self, ip_address: str = UPS_IP_ADDRESS) -> None:
        self.ip_address: str = ip_address

    def get_current_state(self) -> UPSState:
        """Read both voltages in volts and both percentages. Missing values are None."""
        readings: dict[str, int] = asyncio.run(
            _read_oids(
                self.ip_address,
                (
                    _INPUT_VOLTAGE_OID,
                    _OUTPUT_VOLTAGE_OID,
                    _LOAD_PERCENT_OID,
                    _BATTERY_PERCENT_OID,
                ),
            )
        )
        return UPSState(
            input_voltage=readings.get(_INPUT_VOLTAGE_OID),
            output_voltage=readings.get(_OUTPUT_VOLTAGE_OID),
            load_percent=readings.get(_LOAD_PERCENT_OID),
            battery_percent=readings.get(_BATTERY_PERCENT_OID),
        )


async def _read_oids(ip_address: str, oids: tuple[str, ...]) -> dict[str, int]:
    # Slim manages the SNMPv2c dispatcher within this poll's event loop.
    with pysnmp.hlapi.v1arch.asyncio.slim.Slim(version=2) as client:
        error_indication, error_status, _, variable_bindings = await client.get(  # pyright: ignore[reportUnknownMemberType]
            "public",
            ip_address,
            SNMP_PORT,
            *(
                pysnmp.hlapi.v1arch.asyncio.ObjectType(
                    pysnmp.hlapi.v1arch.asyncio.ObjectIdentity(oid)
                )
                for oid in oids
            ),
            timeout=5,
            retries=5,
        )
    if error_indication or error_status:
        return {}

    readings: dict[str, int] = {}
    for binding in variable_bindings:
        value: object = cast(object, binding[1])
        if isinstance(value, pysnmp.hlapi.v1arch.asyncio.Integer32):
            oid: pysnmp.hlapi.v1arch.asyncio.ObjectIdentity = cast(
                pysnmp.hlapi.v1arch.asyncio.ObjectIdentity, binding[0]
            )
            readings[str(oid)] = int(value)
    return readings


def main() -> None:
    state: UPSState = UPSInterface().get_current_state()
    print("Input voltage:", state.input_voltage)
    print("Output voltage:", state.output_voltage)
    print("Load:", state.load_percent)
    print("Battery (%):", state.battery_percent)


if __name__ == "__main__":
    main()
