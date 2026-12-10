# ADR 0007 – Liaison DirectInput maison pour le retour de force

- Statut : acceptée (2026-12), remplace l'[ADR 0003](0003-sdl2-haptics.md)
- Contexte : via SDL2, une force mise à jour 30 fois par seconde donne au SideWinder
  Force Feedback 2 une poussée, puis ne suit plus les changements (essais à la main).
  Les mêmes mises à jour envoyées directement à DirectInput, depuis un prototype en
  ctypes, sont suivies sans à-coup, même avec les options de paramètres qu'utilise
  SDL2. Une turbulence qui suit les rafales et des changements fluides de tous les
  effets en ont besoin.
- Décision : `directinput.py`, notre propre liaison ctypes aux interfaces COM de
  DirectInput 8 dont qfeel a besoin (créer le périphérique, format de données, accès
  exclusif, propriétés de centrage automatique et de gain, créer, démarrer, mettre à
  jour et arrêter les effets). Les mises à jour n'envoient que les paramètres propres à
  l'effet, avec `DIEP_NORESTART`. `joystick.py` garde son rôle et sa surveillance
  (ADR 0003) : les effets arrêtés par MSFS sont rétablis ou recréés.
- Conséquences : plus aucune dépendance tierce (PySDL2 et ses DLL disparaissent) ;
  Windows uniquement, comme MSFS ; environ 500 lignes de liaison, les parties pures
  (GUID, identifiants, échelles, disposition des structures) testées unitairement et
  les appels au périphérique testés à la main. Le portage Rust pourra utiliser les
  mêmes interfaces via la crate `windows`.
- Écartées : garder SDL2 et envoyer moins de mises à jour (le manche ne peut toujours
  pas suivre une rafale, et les changements arrivent en retard) ; des rapports USB
  HID/PID bruts comme FFB-Bridge (plus de code, propre à chaque périphérique, et
  DirectInput se comporte déjà bien).
