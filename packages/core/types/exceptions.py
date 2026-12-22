from typing import ClassVar

import pydantic
import tum_esm_utils


class KnownException(tum_esm_utils.validators.StricterBaseModel):
    """A known exception that can be raised by the system."""

    identifier: str = pydantic.Field(
        ..., description="Stable identifier used to persist this exception type."
    )
    error_message: str = pydantic.Field(
        ..., description="The error message raised by the exception."
    )
    long_description: str = pydantic.Field(
        ...,
        description=(
            "A proper description of the error which will also be rendered in the documentation."
        ),
    )
    min_patience: float = pydantic.Field(
        default=0,
        ge=0,
        allow_inf_nan=False,
        description="Minimum configurable email delay in seconds, except for -1 (disabled).",
    )
    max_patience: float = pydantic.Field(
        default=86400,
        ge=0,
        allow_inf_nan=False,
        description="Maximum configurable email delay in seconds.",
    )
    default_patience: float = pydantic.Field(
        default=300,
        ge=0,
        allow_inf_nan=False,
        description="Default time in seconds before emailing an unresolved exception.",
    )

    @pydantic.model_validator(mode="after")
    def _validate_patience(self) -> "KnownException":
        if not self.min_patience <= self.default_patience <= self.max_patience:
            raise ValueError(
                "Patience must satisfy min_patience <= default_patience <= max_patience"
            )
        return self


class KNOWN_EXCEPTIONS:
    """A collection of known exceptions that can be raised by the system."""

    COVER_DID_NOT_OPEN = KnownException(
        identifier="cover-did-not-open",
        error_message="Enclosure cover did not open.",
        long_description=(
            "This error might have been caused by the enclosures rain sensor being triggered long enough to cause the cover to be closed but too short for PYRA to read from rain sensor in time. This is usually self-resolving after some time since the cover either opens or the rain sensor is triggered long enough for PYRA to read it. If not resolving, the cover might be stuck/the motor might be broken and needs to be checked."
        ),
    )
    COVER_DID_NOT_CLOSE = KnownException(
        identifier="cover-did-not-close",
        default_patience=90,
        error_message="Enclosure cover did not close.",
        long_description=(
            "Even though PYRA requested the enclosure cover to close, it did not reach the closed position. The cover could be blocked or the motor could have an issue. Please check the enclosure cover and motor."
        ),
    )
    STORAGE_ERROR = KnownException(
        identifier="storage-error",
        error_message="The system disk is more than 90% full.",
        long_description=(
            "The system disk is more than 90% full. This can make the operating system unstable and might indicate that the system is producing data faster than it can upload it."
        ),
    )
    LOW_ENERGY_ERROR = KnownException(
        identifier="low-energy-error",
        error_message="The system battery level is below 30%.",
        long_description="The system battery level is below 30%. Check the power supply.",
    )
    PYRA_CORE_CRASHED = KnownException(
        identifier="pyra-core-crashed",
        error_message="PYRA Core is not running and has not been shut down properly.",
        long_description='PYRA core did not shutdown with a graceful shutdown message. Normally this should only happen if the operating system forcefully killed the PYRA core process. This can also happen if the system lost power and booted back up. This error is usually raised by the PYRA UI calling "pyra-cli core is-running" to check whether a proper shutdown happened. It is automatically resolved when the PYRA core is starting again.',
    )

    # TUM enclosure

    TUM_ENCLOSURE_PLC_CONNECTION_ERROR = KnownException(
        identifier="tum-enclosure-plc-connection-error",
        error_message="Could not connect to TUM enclosure PLC.",
        long_description=(
            "PYRA could not establish a connection to the TUM enclosure PLC for several consecutive retries."
        ),
    )
    TUM_ENCLOSURE_RAIN_DETECTED_COVER_NOT_CLOSED = KnownException(
        identifier="tum-enclosure-rain-detected-cover-not-closed",
        default_patience=0,
        error_message="Rain detected but cover is not closed.",
        long_description=("The TUM enclosure reports rain, but the cover did not close yet."),
        # different from COVER_DID_NOT_CLOSE error because now it is quite urgent to close the cover
    )
    TUM_ENCLOSURE_PLC_RESET_FAILED = KnownException(
        identifier="tum-enclosure-plc-reset-failed",
        error_message="TUM enclosure PLC reset was required but did not work",
        long_description=(
            "The TUM enclosure PLC reported that a reset was required but triggering the reset did not resolve the issue."
        ),
    )
    TUM_ENCLOSURE_PLC_ERROR = KnownException(
        identifier="tum-enclosure-plc-error",
        error_message="The TUM enclosure PLC responded unexpectedly.",
        long_description=(
            "Communication with the TUM enclosure PLC failed or a requested PLC value did not update as expected."
        ),
    )

    # AEMET enclosure

    AEMET_ENCLOSURE_DATALOGGER_ERROR = KnownException(
        identifier="aemet-enclosure-datalogger-error",
        error_message="The AEMET enclosure datalogger responded in an unexpected way.",
        long_description=(
            "Communication with the AEMET enclosure datalogger or related power plug failed, returned invalid data, or did not update as expected."
        ),
    )
    AEMET_ENCLOSURE_AVERIA_FAULT = KnownException(
        identifier="aemet-enclosure-averia-fault",
        error_message="The AEMET enclosure reported a persistent AVERIA fault.",
        long_description="The datalogger reported a nonzero AVERIA code for at least 90 seconds.",
    )

    # CamTracker

    CAMTRACKER_CONFIGURATION_ERROR = KnownException(
        identifier="camtracker-configuration-error",
        error_message="PYRA could not read the CamTracker configuration file.",
        long_description=(
            "PYRA could not read the CamTracker configuration file or determine the coordinates from it. Please make sure to configure the correct path for the CamTracker configuration file in the PYRA configuration."
        ),
    )

    # Helios

    HELIOS_CAMERA_ERROR = KnownException(
        identifier="helios-camera-error",
        error_message="Helios camera is not working as expected.",
        long_description=(
            "Helios could not initialize the camera, determine usable exposure settings, open the camera, or take images. This issues is typically raised if the camera is not responding for a while."
        ),
    )

    # OPUS / EM27

    OPUS_CONNECTION_ERROR = KnownException(
        identifier="opus-connection-error",
        error_message="The OPUS HTTP interface is not reachable.",
        long_description=(
            "OPUS started, but the OPUS HTTP interface did not become reachable in time. This can happen if OPUS did not start properly (normally should not happen) or if the localhost is occupied by another application. You can check whether the latter is true by opening http://localhost:8080 in a web browser and checking whether any other application is running there."
        ),
    )

    EM27_CONNECTION_ERROR = KnownException(
        identifier="em27-connection-error",
        error_message="The EM27 HTTP interface is not reachable.",
        long_description=("The EM27 web interface could not be reached under the configured IP."),
    )

    AUTOMATIC_PEAK_POSITIONING_FAILED = KnownException(
        identifier="automatic-peak-positioning-failed",
        default_patience=1800,
        error_message="Automatic Peak Positioning failed",
        long_description=(
            "PYRA could not automatically set the EM27 peak position. This exception resolves when peak positioning succeeds or automatic peak positioning is deactivated."
        ),
    )

    # Infrastructure

    LOCK_TIMEOUT_ERROR = KnownException(
        identifier="lock-timeout-error",
        error_message="PYRA could not acquire a required lock in time.",
        long_description="PYRA uses a lock file to ensure that only one thread can access certain resources at a time. If this lock cannot be acquired in time, this error is raised. In normal operation this should not happen. If you see this error, your computer might be under heavy load so that the operating system does not allow writing to a file in time. Or your disk might be 100% occupied.",
    )

    UNEXPECTED_ERROR = KnownException(
        identifier="unexpected-error",
        default_patience=0,
        error_message="An unexpected error occurred.",
        long_description=(
            "PYRA encountered an error that could not be assigned to a more specific sdocumented exception type. Refer to the traceback for the underlying cause."
        ),
    )

    @classmethod
    def all(cls) -> tuple[KnownException, ...]:
        """Return all registered exception catalog entries."""

        return tuple(value for value in vars(cls).values() if isinstance(value, KnownException))

    @classmethod
    def is_registered(cls, exception_type: KnownException) -> bool:
        """Return whether an object is a registered catalog entry."""

        return any(exception_type is entry for entry in cls.all())


class CataloguedError(Exception):
    """A raised error carrying the catalog entry used for persistent reporting."""

    exception_type: ClassVar[KnownException] = KNOWN_EXCEPTIONS.UNEXPECTED_ERROR


class CamTrackerConfigurationError(CataloguedError):
    exception_type = KNOWN_EXCEPTIONS.CAMTRACKER_CONFIGURATION_ERROR


class LockTimeoutError(CataloguedError, TimeoutError):
    exception_type = KNOWN_EXCEPTIONS.LOCK_TIMEOUT_ERROR


class HeliosCameraError(CataloguedError):
    exception_type = KNOWN_EXCEPTIONS.HELIOS_CAMERA_ERROR


class EM27ConnectionError(CataloguedError):
    """The EM27 did not respond within the operational ping timeout."""

    exception_type = KNOWN_EXCEPTIONS.EM27_CONNECTION_ERROR


class TUMPLCError(CataloguedError):
    """Raised when PLC communication fails or a requested value does not update.

    Can originate from:
    * set_camera_power/_computer/_heater/_router/_spectrometer
    * set_sync_to_tracker/_manual_control
    * set_auto_temperature/_manual_temperature
    """

    exception_type = KNOWN_EXCEPTIONS.TUM_ENCLOSURE_PLC_ERROR


class AEMETDataloggerError(CataloguedError):
    """Raised when the datalogger did not respond as expected."""

    exception_type = KNOWN_EXCEPTIONS.AEMET_ENCLOSURE_DATALOGGER_ERROR
