# Réglages

Chaque force se règle dans un fichier texte commenté. Créez-le avec :

```bash
uv run qfeel --init-config
```

Il est écrit dans `%APPDATA%\qfeel\config.toml` ; `--config FICHIER` en utilise un
autre. Relancez qfeel après une modification. Les réglages absents du fichier gardent
leur valeur par défaut, et une erreur (réglage inconnu, valeur hors limites) arrête
qfeel avec un message qui nomme le réglage.

Les forces sont des fractions de la force maximale du joystick, de `0.0` à `1.0`.

| Section | Réglage | Défaut | Signification |
|---|---|---|---|
| `device` | `gain` | 0.8 | gain général de tous les effets |
| | `update_rate_hz` | 30 | mises à jour des forces par seconde |
| | `vendor_id`, `product_id` | 0x045E, 0x001B | joystick préféré (SideWinder FF2) ; sinon le premier joystick à retour de force |
| `spring` | `minimum` | 0.15 | centrage à l'arrêt |
| | `maximum` | 0.85 | centrage à pleine vitesse |
| | `full_speed_kt` | 140 | vitesse indiquée du centrage maximal |
| | `roll_ratio` | 0.75 | centrage en roulis par rapport au tangage |
| `g_load` | `stiffness_per_g` | 0.15 | centrage en tangage ajouté par G d'écart à 1 G ; 0 désactive |
| `trim` | `pitch_travel` | 0.4 | course du manche au trim de profondeur maximal (fraction de la demi-course) ; 0 désactive |
| | `roll_travel` | 0.3 | idem pour le trim d'ailerons |
| | `invert_pitch`, `invert_roll` | false | inversent le sens du centre compensé |
| `damper` | `strength` | 0.12 | amortissement permanent |
| `stall` | `strength` | 0.45 | tremblement de décrochage |
| | `period_ms` | 70 | période du tremblement (70 ms ≈ 14 Hz) |
| `taxi` | `strength` | 0.22 | vibration de roulage à pleine vitesse |
| | `full_speed_kt` | 60 | vitesse sol de la vibration la plus forte |
| `touchdown` | `strength` | 0.9 | à-coup le plus fort au toucher |
| | `full_rate_fpm` | 600 | taux de chute de l'à-coup le plus fort |
| `simulator` | `simconnect_dll` | vide | chemin complet de `SimConnect.dll` (voir [Installer](install.md)) |

`full_speed_kt` doit correspondre à l'avion piloté : environ 100 kt pour un avion
d'école, 250 kt pour un avion de ligne. L'adaptation automatique à chaque avion est
prévue.
