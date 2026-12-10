# Contributing

1. `uv sync`, then `uv run pre-commit install`.
2. Branch from `main` as `<type>/<short-description>`; Conventional Commits
   (`feat:`, `fix:`, `docs:`…): release-please derives the next version and the
   changelog from them.
3. Rules go in pure modules (`model`, `settings`, `telemetry`) with unit tests;
   `joystick.py` and `cli.py` stay thin adapters.
4. Before opening a pull request: `uv run poe check` (same checks as CI). Then check by
   hand with your joystick: `uv run qfeel --demo`, and a short flight for changes that
   touch the simulator side. Say in the pull request what you tested and on which
   joystick.
5. Update the documentation in the same pull request: `docs/en/` is the source,
   `docs/fr/` its French mirror (same files and headings). `uv run poe docs` builds the
   site strictly (as CI does), `uv run poe docs-serve` previews it.

Never commit `SimConnect.dll` ([ADR 0002](adr/0002-own-simconnect-binding.md)).
