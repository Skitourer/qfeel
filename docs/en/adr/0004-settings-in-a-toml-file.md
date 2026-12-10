# ADR 0004 – Settings in a TOML file

- Status: accepted (2026-12)
- Context: simmers tune forces by feel and are not used to environment variables
  (the conventions' default); the Rust version and its settings application must read
  the same settings.
- Decision: a commented `config.toml` in `%APPDATA%\qfeel`, written by
  `qfeel --init-config` from the packaged `default_config.toml`, which is also the
  single source of default values. User files override only the settings they contain;
  unknown settings, wrong types and out-of-range values stop qfeel with a message
  naming the setting.
- Consequences: tuning needs no code or shell knowledge; TOML is read by the standard
  library (`tomllib`) and by Rust; declared as a project exception in `AGENTS.md`.
- Rejected: environment variables (unfriendly for a desktop tool); JSON (no comments);
  INI (no types).
