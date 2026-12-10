"""Command line: run with the simulator, run the demo, or write the configuration file.

Adapter layer (devices, simulator, files): tested by hand, see ``docs/en/contributing.md``.
"""

import argparse
import logging
import os
import sys
import time
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

from qfeel import demo, telemetry
from qfeel.joystick import DeviceError, Joystick
from qfeel.logfiles import debug_logs_to_delete, log_name
from qfeel.model import ForceModel
from qfeel.settings import (
    Settings,
    SettingsError,
    default_config_path,
    default_config_text,
    load_settings,
)
from qfeel.simconnect import (
    DataMessage,
    ExceptionMessage,
    QuitMessage,
    SimConnect,
    SimulatorUnavailable,
    find_simconnect_dll,
)

LOG = logging.getLogger("qfeel")

CONNECT_RETRY_S = 5.0
# Without data for this long (menus, loading screens, pause) the stick only centres
# gently: forces computed from an old state would feel wrong.
STALE_AFTER_S = 1.0
# Without data for this long the connection is reopened, in case the simulator
# vanished without saying goodbye.
RECONNECT_AFTER_S = 60.0


def main() -> None:
    """Entry point of the ``qfeel`` and ``qfeelw`` commands."""
    arguments = _parser().parse_args()
    config_path = arguments.config or default_config_path(os.environ)
    if arguments.init_config:
        sys.exit(_write_config(config_path))
    _setup_logging(arguments.debug)
    try:
        settings = load_settings(config_path)
    except SettingsError as error:
        LOG.error("invalid configuration: %s", error)
        sys.exit(2)
    sys.exit(_run(settings, arguments))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qfeel",
        description="Dynamic force feedback for Microsoft Flight Simulator 2024. "
        "Waits for the simulator, then exits when it closes.",
    )
    parser.add_argument(
        "--demo", action="store_true", help="play a demo flight without the simulator"
    )
    parser.add_argument(
        "--speed", type=float, default=1.0, help="demo speed factor (e.g. 4)"
    )
    parser.add_argument(
        "--debug", action="store_true", help="log every value read and sent"
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="configuration file (default: %%APPDATA%%/qfeel/config.toml)",
    )
    parser.add_argument(
        "--init-config",
        action="store_true",
        help="write the default configuration file and exit",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('qfeel')}"
    )
    return parser


def _write_config(path: Path) -> int:
    if path.exists():
        print(
            f"{path} already exists; delete it first to start again from the defaults."
        )
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(default_config_text(), "utf-8")
    print(f"Configuration written to {path}")
    return 0


def _log_folder() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    folder = Path(base) if base else Path.home() / ".local" / "state"
    return folder / "qfeel"


def _setup_logging(debug: bool) -> None:
    folder = _log_folder()
    folder.mkdir(parents=True, exist_ok=True)
    if debug:
        existing = [path.name for path in folder.iterdir()]
        for name in debug_logs_to_delete(existing):
            (folder / name).unlink()
    log_file = folder / log_name(debug, datetime.now())
    handlers: list[logging.Handler] = [
        logging.FileHandler(log_file, mode="w", encoding="utf-8")
    ]
    if sys.stdout is not None:  # None under qfeelw / pythonw: no console
        handlers.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(
        level=logging.DEBUG if debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
    )
    LOG.info("log file: %s", log_file)


def _run(settings: Settings, arguments: argparse.Namespace) -> int:
    try:
        joystick = Joystick(settings)
    except DeviceError as error:
        LOG.error("%s", error)
        return 1
    try:
        if arguments.demo:
            _play_demo(joystick, settings, arguments.speed)
            return 0
        return _fly_with_simulator(joystick, settings)
    except KeyboardInterrupt:
        return 0
    finally:
        joystick.close()
        LOG.info("force feedback released")


def _play_demo(joystick: Joystick, settings: Settings, speed: float) -> None:
    model = ForceModel(settings)
    period = 1 / settings.device.update_rate_hz
    for phase in demo.PHASES:
        LOG.info("demo: %s", phase.name)
        start = time.monotonic()
        while (elapsed := (time.monotonic() - start) * speed) < phase.duration_s:
            joystick.apply(
                model.update(phase.state_at(elapsed), now_s=time.monotonic())
            )
            time.sleep(period)


def _fly_with_simulator(joystick: Joystick, settings: Settings) -> int:
    dll = find_simconnect_dll(
        settings.simulator.simconnect_dll,
        os.environ,
        [Path(sys.executable).parent, Path.cwd()],
    )
    if dll is None:
        LOG.error(
            "SimConnect.dll not found. Install the MSFS SDK or set [simulator] "
            "simconnect_dll in the configuration file (see the install guide)."
        )
        return 1
    LOG.info("waiting for Flight Simulator...")
    while True:
        simulator = _connect(joystick, dll)
        try:
            if _follow_flight(simulator, joystick, settings):
                LOG.info("Flight Simulator closed")
                return 0
        except SimulatorUnavailable as error:
            LOG.warning("connection lost (%s), reconnecting", error)
        finally:
            simulator.close()


def _connect(joystick: Joystick, dll: Path) -> SimConnect:
    while True:
        simulator = None
        try:
            simulator = SimConnect(dll)
            simulator.request(telemetry.VARIABLES)
        except SimulatorUnavailable:
            if simulator is not None:
                simulator.close()
            joystick.relax()
            joystick.keep_alive()
            time.sleep(CONNECT_RETRY_S)
            continue
        LOG.info("connected to Flight Simulator")
        return simulator


def _follow_flight(
    simulator: SimConnect, joystick: Joystick, settings: Settings
) -> bool:
    """Apply forces until the simulator quits (True) or goes silent (False)."""
    model = ForceModel(settings)
    period = 1 / settings.device.update_rate_hz
    state = None
    last_data = time.monotonic()
    while True:
        started = time.monotonic()
        for message in simulator.receive():
            match message:
                case QuitMessage():
                    return True
                case DataMessage(values=values):
                    state = telemetry.state_from_values(values)
                    last_data = started
                case ExceptionMessage(code=code, index=index):
                    LOG.warning("SimConnect exception %d (parameter %d)", code, index)
                case _:
                    pass
        silence = started - last_data
        if silence > RECONNECT_AFTER_S:
            return False
        if state is None or silence > STALE_AFTER_S:
            joystick.relax()
        else:
            forces = model.update(state, now_s=started)
            joystick.apply(forces)
            if forces.touchdown_jolt:
                LOG.info(
                    "touchdown at %.0f ft/min, jolt %.0f%%",
                    model.last_touchdown_rate_fpm(),
                    forces.touchdown_jolt * 100,
                )
            LOG.debug("%s -> %s", state, forces)
        joystick.keep_alive()
        time.sleep(max(0.0, period - (time.monotonic() - started)))
