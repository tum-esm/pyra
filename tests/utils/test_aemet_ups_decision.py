from typing import Literal

import pytest
from tum_esm_utils.validators import StrictSimpleIPv4Adress

from packages.core.interfaces.enclosures.aemet import AEMETEnclosureInterface
from packages.core.types.enclosures.aemet import AEMETEnclosureConfig, AEMETEnclosureState


@pytest.mark.ci
def test_get_new_ups_decision() -> None:
    cases: list[
        tuple[
            Literal["charge", "remaining-time", "both"],
            tuple[float | None, float | None],
            tuple[float | None, float | None],
            bool,
            bool | None,
        ]
    ] = [
        # Charge-only decisions ignore remaining time, including missing or low values.
        ("charge", (30, None), (30, None), True, False),
        ("charge", (70, None), (70, None), True, True),
        ("charge", (70, 5), (70, 5), True, True),
        ("charge", (50, 20), (50, 20), True, None),
        ("charge", (40, 20), (40, 20), True, None),
        ("charge", (60, 20), (60, 20), True, None),
        ("charge", (30, 20), (70, 20), True, None),
        ("charge", (70, 20), (30, 20), True, None),
        ("charge", (None, 20), (30, 20), True, None),
        ("charge", (30, 20), (None, 20), True, None),
        ("charge", (None, 20), (None, 20), True, None),
        # Remaining-time decisions ignore charge.
        ("remaining-time", (None, 5), (None, 5), True, False),
        ("remaining-time", (None, 20), (None, 20), True, True),
        ("remaining-time", (30, 20), (30, 20), True, True),
        ("remaining-time", (70, 12), (70, 12), True, None),
        ("remaining-time", (70, 10), (70, 10), True, None),
        ("remaining-time", (70, 15), (70, 15), True, None),
        ("remaining-time", (70, None), (70, 5), True, None),
        ("remaining-time", (70, 5), (70, None), True, None),
        # One consistently low metric stops measurements even if the other is intermediate.
        ("both", (30, 12), (30, 12), True, False),
        ("both", (50, 5), (50, 5), True, False),
        ("both", (30, 12), (30, 20), True, False),
        ("both", (30, 10), (30, 15), True, False),
        ("both", (40, 5), (60, 5), True, False),
        ("both", (30, 5), (30, 5), True, False),
        # Both selected metrics must be high in both readings to resume.
        ("both", (70, 20), (70, 20), True, True),
        ("both", (50, 20), (70, 20), True, None),
        ("both", (70, 20), (70, 12), True, None),
        # Alternating low metrics deliberately preserve the previous decision.
        ("both", (30, 20), (70, 5), True, None),
        ("both", (70, 5), (30, 20), True, None),
        # A missing selected value in either reading preserves the decision.
        ("both", (None, 5), (30, 5), True, None),
        ("both", (30, 5), (None, 5), True, None),
        ("both", (30, None), (30, 5), True, None),
        ("both", (30, 5), (30, None), True, None),
        ("both", (None, None), (None, None), True, None),
        # Disabling the logic always allows measurements.
        ("both", (30, 5), (30, 5), False, True),
        ("both", (None, None), (None, None), False, True),
    ]
    for metric, previous_values, new_values, enabled, expected in cases:
        config = AEMETEnclosureConfig(
            datalogger_ip=StrictSimpleIPv4Adress("10.10.0.5"),
            datalogger_port=80,
            datalogger_username="",
            datalogger_password="",
            em27_power_plug_ip=StrictSimpleIPv4Adress("10.10.0.2"),
            em27_power_plug_port=80,
            em27_power_plug_username="",
            em27_power_plug_password="",
            ups_ip=StrictSimpleIPv4Adress("10.10.0.7"),
            ups_port=161,
            ups_username="",
            ups_password="",
            ups_shutdown_charge_threshold=40,
            ups_resume_charge_threshold=60,
            ups_shutdown_time_threshold=10,
            ups_resume_time_threshold=15,
            ups_threshold_metric=metric,
            use_em27_power_plug=False,
            connect_to_ups=True,
            use_ups_shutdown_logic=enabled,
            controlled_by_user=False,
        )
        for previous_decision in (None, True, False):
            previous_state = AEMETEnclosureState(
                ups_state_allows_measurements=previous_decision,
                ups_battery_charge_percent=previous_values[0],
                ups_estimated_time_remaining_minutes=previous_values[1],
            )
            new_state = AEMETEnclosureState(
                ups_battery_charge_percent=new_values[0],
                ups_estimated_time_remaining_minutes=new_values[1],
            )
            decision = AEMETEnclosureInterface._get_new_ups_decision(  # pyright: ignore[reportPrivateUsage]
                config, previous_state, new_state
            )
            assert decision is (
                expected if expected is not None else previous_decision is not False
            ), (metric, previous_values, new_values, enabled, previous_decision)
