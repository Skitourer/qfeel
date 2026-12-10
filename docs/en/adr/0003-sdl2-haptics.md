# ADR 0003 – Force feedback through SDL2 haptics, with a watchdog

- Status: superseded by [ADR 0007](0007-own-directinput-binding.md) (2026-12); the
  watchdog stays
- Context: force-feedback sticks such as the SideWinder Force Feedback 2 are driven
  through DirectInput. MSFS resets the device when it starts and when a flight loads:
  effects stop without any error (updates still succeed) and the stick's own centring
  comes back, so the first real flight felt nothing.
- Decision: SDL2's haptic API (PySDL2 with the `pysdl2-dll` binaries, zlib and MPL-2.0)
  plays permanent spring, damper and sine effects plus one-shot jolts. Once per second
  `Joystick.keep_alive` reads each effect's status; stopped effects get their parameters
  again and restart (or are recreated), and the device's own centring is turned off
  again.
- Consequences: works with any DirectInput force-feedback stick; effects come back
  within a second after a reset; SDL2 also exists for Rust.
- Rejected: raw DirectInput through COM in ctypes (much more code for the same
  result); restarting every effect at each update (audible glitches in vibrations).
