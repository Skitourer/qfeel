import tomllib
from pathlib import Path

import pytest

from qfeel.settings import (
    SettingsError,
    default_config_path,
    default_config_text,
    load_settings,
)


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.toml"
    path.write_text(text, "utf-8")
    return path


def test_defaults_load_without_a_user_file(tmp_path: Path) -> None:
    settings = load_settings(tmp_path / "missing.toml")
    assert settings.device.vendor_id == 0x045E
    assert settings.spring.minimum == 0.15
    assert settings.simulator.simconnect_dll == ""


def test_default_file_is_valid_toml() -> None:
    assert "spring" in tomllib.loads(default_config_text())


def test_user_file_overrides_only_its_settings(tmp_path: Path) -> None:
    settings = load_settings(write(tmp_path, "[spring]\nmaximum = 0.7\n"))
    assert settings.spring.maximum == 0.7
    assert settings.spring.minimum == 0.15


def test_integers_are_accepted_for_decimal_settings(tmp_path: Path) -> None:
    settings = load_settings(write(tmp_path, "[device]\ngain = 1\n"))
    assert settings.device.gain == 1.0
    assert isinstance(settings.device.gain, float)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("[sprung]\nmaximum = 0.5\n", "unknown section [sprung]"),
        ("[spring]\nmaxi = 0.5\n", "unknown setting [spring] maxi"),
        ("spring = 3\n", "[spring] must be a section"),
        ("[spring]\nmaximum = 1.5\n", "[spring] maximum must be between 0.0 and 1.0"),
        ("[spring]\nmaximum = 'high'\n", "[spring] maximum must be of type float"),
        (
            "[device]\nupdate_rate_hz = 2.5\n",
            "[device] update_rate_hz must be of type int",
        ),
        ("[device]\ngain = true\n", "[device] gain must be a number"),
        ("[trim]\ninvert_pitch = 1\n", "[trim] invert_pitch must be of type bool"),
        ("[trim]\npitch_travel = 2\n", "[trim] pitch_travel must be between"),
        ("[taxi]\nfull_speed_kt = 0\n", "[taxi] full_speed_kt must be at least 1"),
        (
            "[spring]\nminimum = 0.9\nmaximum = 0.5\n",
            "minimum must not be greater than maximum",
        ),
        ("[spring\n", "config.toml"),
    ],
)
def test_invalid_files_say_what_to_fix(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(
        SettingsError, match=message.replace("[", r"\[").replace("]", r"\]")
    ):
        load_settings(write(tmp_path, text))


def test_config_lives_in_appdata_on_windows() -> None:
    path = default_config_path({"APPDATA": "C:/Users/pilot/AppData/Roaming"})
    assert path == Path("C:/Users/pilot/AppData/Roaming/qfeel/config.toml")


def test_config_falls_back_to_home_config_folder() -> None:
    assert default_config_path({}) == Path.home() / ".config" / "qfeel" / "config.toml"
