# Install

qfeel runs on Windows, next to MSFS 2024.

## 1. Requirements

- A force-feedback joystick recognised by Windows (Control Panel → Game Controllers).
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the
  right Python by itself.
- `SimConnect.dll`, the library MSFS add-ons use to talk to the simulator. It belongs
  to Microsoft and qfeel cannot ship it ([ADR 0002](adr/0002-own-simconnect-binding.md)):
  install the free **MSFS 2024 SDK**. In MSFS, turn on *Developer mode* (Options →
  General → Developers), then use *Help → SDK Installer* in the developer menu bar.

qfeel looks for `SimConnect.dll`, in this order:

1. the path set in the settings file (`[simulator] simconnect_dll`);
2. `SimConnect SDK/lib/SimConnect.dll` inside the folder named by the `MSFS2024_SDK` or
   `MSFS_SDK` environment variable (set by the SDK installer);
3. next to the Python interpreter running qfeel, then in the current folder.

## 2. Install qfeel

```bash
git clone https://github.com/Skitourer/qfeel
cd qfeel
uv sync
```

## 3. Check the joystick

```bash
uv run qfeel --demo
```

A one-minute demo flight plays every effect: taxi, take-off, cruise, stall, landing.
`--speed 4` plays it four times faster.

## 4. Fly

```bash
uv run qfeel
```

qfeel waits for the simulator, applies forces during flights and exits when MSFS
closes. Start it before or after MSFS, as you like. `uv run qfeelw` does the same
without a console window.

The log is written to `%LOCALAPPDATA%\qfeel\qfeel.log`, replaced at each run. With
`--debug`, every value read and sent is logged too, in a dated file of its own
(`qfeel-debug-YYYYMMDD-HHMMSS.log`, the 5 most recent are kept), so a later run does
not erase it. Attach the log to bug reports.

## Joystick bindings in MSFS

qfeel only plays forces: axes and buttons are still bound in MSFS (Options →
Controls), as for any joystick.
