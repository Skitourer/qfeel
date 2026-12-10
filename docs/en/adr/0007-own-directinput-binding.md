# ADR 0007 – Own DirectInput binding for force feedback

- Status: accepted (2026-12), supersedes [ADR 0003](0003-sdl2-haptics.md)
- Context: through SDL2, a force updated 30 times per second gives the SideWinder
  Force Feedback 2 one push, then no longer follows the changes (hand tests). The same
  updates sent to DirectInput directly, from a ctypes prototype, are followed smoothly,
  even with the parameter flags SDL2 uses. Gust-following turbulence and smooth
  changes of every effect need this.
- Decision: `directinput.py`, our own ctypes binding to the DirectInput 8 COM
  interfaces qfeel needs (create the device, data format, exclusive access, auto-centre
  and gain properties, create, start, update and stop effects). Updates send only the
  type-specific parameters, with `DIEP_NORESTART`. `joystick.py` keeps its role and its
  watchdog (ADR 0003): effects stopped by MSFS are restored or recreated.
- Consequences: no third-party dependency left (PySDL2 and its DLLs go); Windows only,
  as MSFS; about 500 lines of binding, the pure parts (GUIDs, ids, scales, structure
  layouts) unit-tested and the device calls tested by hand. The Rust port can use the
  same interfaces through the `windows` crate.
- Rejected: keep SDL2 and send fewer updates (the stick still cannot follow a gust,
  and changes arrive late); raw USB HID/PID reports like FFB-Bridge (more code,
  device-specific, and DirectInput already behaves).
