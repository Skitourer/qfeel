# ADR 0003 – Retour de force via SDL2, avec surveillance

- Statut : remplacée par l'[ADR 0007](0007-own-directinput-binding.md) (2026-12) ; la
  surveillance reste
- Contexte : les joysticks à retour de force comme le SideWinder Force Feedback 2 se
  pilotent via DirectInput. MSFS réinitialise le périphérique à son démarrage et au
  chargement d'un vol : les effets s'arrêtent sans erreur (les mises à jour réussissent
  toujours) et le centrage d'origine revient, si bien que le premier vrai vol n'a rien
  fait ressentir.
- Décision : l'API haptique de SDL2 (PySDL2 avec les binaires `pysdl2-dll`, zlib et
  MPL-2.0) joue des effets permanents ressort, amortisseur et sinus, plus des à-coups
  ponctuels. Chaque seconde, `Joystick.keep_alive` lit l'état de chaque effet ; les
  effets arrêtés reçoivent à nouveau leurs paramètres et redémarrent (ou sont recréés),
  et le centrage d'origine est de nouveau coupé.
- Conséquences : fonctionne avec tout joystick à retour de force DirectInput ; les
  effets reviennent en moins d'une seconde après une réinitialisation ; SDL2 existe
  aussi en Rust.
- Écartées : DirectInput brut via COM en ctypes (beaucoup plus de code pour le même
  résultat) ; relancer tous les effets à chaque mise à jour (à-coups audibles dans les
  vibrations).
