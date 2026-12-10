"""Settings: defaults from ``default_config.toml``, overridden by the user's file.

The packaged ``default_config.toml`` is the single source of default values and the
commented template written by ``qfeel --init-config`` (ADR 0004).
"""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from importlib import resources
from pathlib import Path
from typing import Any, get_type_hints

DEFAULT_CONFIG_NAME = "default_config.toml"
FRACTION = (0.0, 1.0)


class SettingsError(ValueError):
    """The configuration file is invalid; the message says what to fix."""


def _limits(
    low: float, high: float | None = None
) -> dict[str, tuple[float, float | None]]:
    return {"range": (low, high)}


@dataclass(frozen=True, slots=True)
class DeviceSettings:
    """Joystick selection and update rate."""

    gain: float = field(metadata=_limits(*FRACTION))
    update_rate_hz: int = field(metadata=_limits(1, 1000))
    vendor_id: int = field(metadata=_limits(0, 0xFFFF))
    product_id: int = field(metadata=_limits(0, 0xFFFF))


@dataclass(frozen=True, slots=True)
class SpringSettings:
    """Centring force that grows with airspeed."""

    minimum: float = field(metadata=_limits(*FRACTION))
    maximum: float = field(metadata=_limits(*FRACTION))
    full_speed_kt: float = field(metadata=_limits(1))
    roll_ratio: float = field(metadata=_limits(*FRACTION))


@dataclass(frozen=True, slots=True)
class GLoadSettings:
    """Pitch stiffness added by the load factor."""

    stiffness_per_g: float = field(metadata=_limits(*FRACTION))


@dataclass(frozen=True, slots=True)
class TrimSettings:
    """Spring centre moved to the trimmed position."""

    pitch_travel: float = field(metadata=_limits(*FRACTION))
    roll_travel: float = field(metadata=_limits(*FRACTION))
    invert_pitch: bool
    invert_roll: bool


@dataclass(frozen=True, slots=True)
class DamperSettings:
    """Permanent damping."""

    strength: float = field(metadata=_limits(*FRACTION))


@dataclass(frozen=True, slots=True)
class StallSettings:
    """Buffet while the stall warning is on."""

    strength: float = field(metadata=_limits(*FRACTION))
    period_ms: int = field(metadata=_limits(10, 1000))


@dataclass(frozen=True, slots=True)
class TaxiSettings:
    """Ground rumble that grows with ground speed."""

    strength: float = field(metadata=_limits(*FRACTION))
    full_speed_kt: float = field(metadata=_limits(1))


@dataclass(frozen=True, slots=True)
class TouchdownSettings:
    """Jolt at touchdown, proportional to the sink rate."""

    strength: float = field(metadata=_limits(*FRACTION))
    full_rate_fpm: float = field(metadata=_limits(1))


@dataclass(frozen=True, slots=True)
class SimulatorSettings:
    """Connection to the simulator."""

    simconnect_dll: str


@dataclass(frozen=True, slots=True)
class Settings:
    """All settings, one attribute per section of the configuration file."""

    device: DeviceSettings
    spring: SpringSettings
    g_load: GLoadSettings
    trim: TrimSettings
    damper: DamperSettings
    stall: StallSettings
    taxi: TaxiSettings
    touchdown: TouchdownSettings
    simulator: SimulatorSettings


def default_config_text() -> str:
    """Return the commented default configuration file."""
    return resources.files("qfeel").joinpath(DEFAULT_CONFIG_NAME).read_text("utf-8")


def default_config_path(environment: Mapping[str, str]) -> Path:
    """Return where the user's configuration file lives on this machine."""
    appdata = environment.get("APPDATA")
    base = Path(appdata) if appdata else Path.home() / ".config"
    return base / "qfeel" / "config.toml"


def load_settings(path: Path | None) -> Settings:
    """Load the defaults, then the user's file at ``path`` if it exists."""
    values = tomllib.loads(default_config_text())
    if path is not None and path.is_file():
        try:
            user_values = tomllib.loads(path.read_text("utf-8"))
        except tomllib.TOMLDecodeError as error:
            raise SettingsError(f"{path}: {error}") from error
        _merge(values, user_values, source=str(path))
    return settings_from_mapping(values)


def settings_from_mapping(values: Mapping[str, Any]) -> Settings:
    """Build and validate settings from a complete mapping of sections."""
    sections: dict[str, Any] = {}
    for section in fields(Settings):
        section_class = get_type_hints(Settings)[section.name]
        sections[section.name] = _build_section(
            section.name, section_class, values[section.name]
        )
    settings = Settings(**sections)
    if settings.spring.minimum > settings.spring.maximum:
        raise SettingsError("[spring] minimum must not be greater than maximum")
    return settings


def _merge(defaults: dict[str, Any], user: Mapping[str, Any], source: str) -> None:
    for section, user_section in user.items():
        if section not in defaults:
            raise SettingsError(f"{source}: unknown section [{section}]")
        if not isinstance(user_section, dict):
            raise SettingsError(f"{source}: [{section}] must be a section")
        for key, value in user_section.items():  # pyright: ignore[reportUnknownVariableType]
            if key not in defaults[section]:
                raise SettingsError(f"{source}: unknown setting [{section}] {key}")
            defaults[section][key] = value


def _build_section(name: str, section_class: type, values: Mapping[str, Any]) -> Any:
    hints = get_type_hints(section_class)
    arguments: dict[str, Any] = {}
    for item in fields(section_class):
        value = values[item.name]
        label = f"[{name}] {item.name}"
        arguments[item.name] = _check_value(label, hints[item.name], value)
        if "range" in item.metadata:
            low, high = item.metadata["range"]
            if value < low or (high is not None and value > high):
                bounds = (
                    f"between {low} and {high}"
                    if high is not None
                    else f"at least {low}"
                )
                raise SettingsError(f"{label} must be {bounds}, got {value}")
    return section_class(**arguments)


def _check_value(label: str, expected: type, value: object) -> object:
    # bool is a subclass of int in Python: reject it explicitly for numbers.
    if isinstance(value, bool) and expected is not bool:
        raise SettingsError(f"{label} must be a number, got {value}")
    if expected is float and isinstance(value, int | float):
        return float(value)
    if not isinstance(value, expected):
        raise SettingsError(
            f"{label} must be of type {expected.__name__}, got {value!r}"
        )
    return value
