# Contributing

1. `uv sync`, then `uv run pre-commit install`.
2. Branch from `main` as `<type>/<short-description>`; Conventional Commits
   (`feat:`, `fix:`, `docs:`…): release-please derives the next version and the
   CHANGELOG from them.
3. Rules go in pure modules (`model`, `settings`, `telemetry`) with unit tests;
   `joystick.py` and `cli.py` stay thin adapters.
4. Before opening a PR: `uv run poe check` (same checks as CI), then `uv run qfeel --demo`
   on your joystick, and a short flight for changes on the simulator side.
5. Update the documentation in the same PR: `docs/en/` is the source, `docs/fr/` its
   French mirror (same files and headings); `README.md` / `README.fr.md` stay short.
   The full guide is the
   [Contributing page](https://skitourer.github.io/qfeel/contributing/).

Never commit `SimConnect.dll`: it belongs to Microsoft (ADR 0002).
