# ADR 0001 – Python first, Rust later

- Status: accepted (2026-12)
- Context: the effects and their tuning are still being found by feel and by watching
  how MSFS behaves (it resets the device, for instance); a single small Windows
  executable and a settings application matter for users later.
- Decision: develop in Python while the behaviour settles; port to Rust for v1.0 with a
  settings application (tray icon, live tuning, MSFS control profiles) that reads the
  same `config.toml` (ADR 0004).
- Consequences: fast iteration now; the port starts from a known behaviour and tests to
  match; until then users need `uv` (a packaged `.exe` is planned).
- Rejected: Rust now (slower iteration while tuning, less mature SimConnect and haptics
  crates); staying in Python for good (heavy executables, antivirus false positives,
  heavy GUI toolkits).
