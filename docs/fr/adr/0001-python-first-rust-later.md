# ADR 0001 – Python d'abord, Rust ensuite

- Statut : acceptée (2026-12)
- Contexte : les effets et leurs réglages se cherchent encore au ressenti et en
  observant le comportement de MSFS (qui réinitialise le joystick, par exemple) ; un
  petit exécutable Windows unique et une application de réglages compteront plus tard
  pour les utilisateurs.
- Décision : développer en Python tant que le comportement se stabilise ; porter en
  Rust pour la v1.0 avec une application de réglages (icône dans la barre des tâches,
  réglage avec ressenti immédiat, profils de commandes MSFS) qui lit le même
  `config.toml` (ADR 0004).
- Conséquences : itérations rapides maintenant ; le portage part d'un comportement
  connu et de tests à reproduire ; d'ici là les utilisateurs ont besoin de `uv` (un
  `.exe` empaqueté est prévu).
- Écartées : Rust tout de suite (itérations plus lentes pendant les réglages, crates
  SimConnect et retour de force moins mûres) ; rester en Python pour de bon
  (exécutables lourds, faux positifs antivirus, interfaces graphiques lourdes).
