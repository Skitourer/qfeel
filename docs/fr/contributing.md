# Contribuer

1. `uv sync`, puis `uv run pre-commit install`.
2. Créer une branche depuis `main` nommée `<type>/<description-courte>` ; Conventional
   Commits (`feat:`, `fix:`, `docs:`…) : release-please en déduit la version suivante et
   le journal des modifications.
3. Les règles vont dans les modules purs (`model`, `settings`, `telemetry`) avec des
   tests unitaires ; `joystick.py` et `cli.py` restent de simples adaptateurs.
4. Avant d'ouvrir une pull request : `uv run poe check` (mêmes vérifications que la CI).
   Puis vérifier à la main avec votre joystick : `uv run qfeel --demo`, et un court vol
   pour les changements côté simulateur. Indiquez dans la pull request ce que vous avez
   testé et sur quel joystick.
5. Mettre à jour la documentation dans la même pull request : `docs/en/` est la source,
   `docs/fr/` son miroir français (mêmes fichiers et titres). `uv run poe docs` construit
   le site en mode strict (comme la CI), `uv run poe docs-serve` le prévisualise.

Ne jamais committer `SimConnect.dll` ([ADR 0002](adr/0002-own-simconnect-binding.md)).
