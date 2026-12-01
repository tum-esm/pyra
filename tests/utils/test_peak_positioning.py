import shutil
import time
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from packages.core.interfaces import EM27Interface
from packages.core.threads.opus_thread import OpusThread
from tests.fixtures import SAMPLE_CONFIG


# Each entry contains the recorded ABP, the forward-pass peak index, and the corrected ABP.
EXPECTED_RESULTS: dict[str, tuple[int, int, int]] = {
    "mc20220602.ifg.0210": (60087, 57130, 60089),
    "mc20220602.ifg.0211": (60087, 57130, 60089),
    "so20170608.ifg.000": (59668, 57129, 59669),
    "so20170609.ifg.050": (59664, 57129, 59665),
}


@pytest.mark.ci
def test_peak_positioning(tmp_path: Path) -> None:
    interferogram_directory = Path(__file__).resolve().parents[1] / "data" / "interferograms"
    interferograms = sorted(interferogram_directory.glob("*/*.ifg.*"))
    assert {path.name for path in interferograms} == EXPECTED_RESULTS.keys()

    config = SAMPLE_CONFIG.model_copy(deep=True)
    for interferogram in interferograms:
        expected_abp, expected_peak, expected_corrected_abp = EXPECTED_RESULTS[interferogram.name]
        measurement_directory = tmp_path / interferogram.name
        measurement_directory.mkdir()
        config.opus.interferogram_path = str(measurement_directory)

        # Peak positioning requires five recent files with the same ABP and peak.
        measurements = [
            measurement_directory / f"{index}-{interferogram.name}" for index in range(5)
        ]
        for measurement in measurements:
            shutil.copyfile(interferogram, measurement)

        peak_position_cache: dict[str, tuple[int, int, int]] = {}
        with (
            patch.object(OpusThread, "peak_position_cache", peak_position_cache),
            patch.object(
                EM27Interface, "get_last_powerup_timestamp", return_value=time.time() - 300
            ),
            patch.object(EM27Interface, "set_peak_position") as set_peak_position,
        ):
            OpusThread.set_peak_position(config, Mock())
            assert peak_position_cache == dict.fromkeys(
                map(str, measurements), (expected_abp, expected_peak, 114256)
            ), interferogram.name
            set_peak_position.assert_called_once_with(config.opus.em27_ip, expected_corrected_abp)
